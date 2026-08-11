"""Rotas web (Blueprint único `projetos`). Nenhuma regra de cálculo mora
aqui — tudo delega para `app.services.calculo_financeiro` /
`app.services.snapshots`; a rota só faz parse/validação de formulário,
leitura/gravação via ORM e escolha de template."""
from __future__ import annotations

import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from app.db import get_session
from app.models import (
    Aprovacao,
    EmpresaConfig,
    FonteRecurso,
    Gasto,
    MembroEquipe,
    MetaQuantitativa,
    ParametroProjeto,
    Premissa,
    Projeto,
    Receita,
    RegimeTributario,
    SnapshotIndicadores,
)
from app.services.calculo_financeiro import (
    AVISO_EVA_APROXIMADO,
    calcular_projeto,
    calcular_wacc,
    receita_mensal_equivalente,
)
from app.services.grafico import montar_dados_grafico
from app.services.snapshots import gerar_snapshot
from app.utils import validacoes
from app.utils.formatacao import parse_decimal_pt_br, parse_percentual_pt_br
from app.web.abas import ABAS

bp = Blueprint("projetos", __name__)


# --------------------------------------------------------------------------
# Helpers internos
# --------------------------------------------------------------------------
def _empresa(session) -> EmpresaConfig:
    empresa = session.query(EmpresaConfig).first()
    if empresa is None:
        abort(500, "empresa_config não cadastrada — rode `python seeds.py`.")
    return empresa


def _projeto_ou_404(session, projeto_id: int) -> Projeto:
    projeto = session.get(Projeto, projeto_id)
    if projeto is None:
        abort(404)
    return projeto


def _contexto(session, projeto: Projeto, slug: str, **extra) -> dict:
    base = {
        "projeto": projeto,
        "abas": ABAS,
        "aba_ativa": slug,
        "empresa": _empresa(session),
    }
    base.update(extra)
    return base


def _parse_int_opcional(valor: str | None) -> int | None:
    if valor is None or valor.strip() == "":
        return None
    return int(valor)


def _parse_data_opcional(valor: str | None):
    if not valor:
        return None
    return date.fromisoformat(valor)


# --------------------------------------------------------------------------
# Início / lista de projetos
# --------------------------------------------------------------------------
@bp.route("/")
def index():
    return redirect(url_for("projetos.lista_projetos"))


@bp.route("/projetos")
def lista_projetos():
    session = get_session()
    projetos = session.query(Projeto).order_by(Projeto.atualizado_em.desc()).all()
    return render_template("lista_projetos.html", projetos=projetos, empresa=_empresa(session))


@bp.route("/projetos/novo", methods=["POST"])
def criar_projeto():
    session = get_session()
    empresa = _empresa(session)
    regime_padrao = session.query(RegimeTributario).filter_by(ativo=True).first()
    if regime_padrao is None:
        flash("Nenhum regime tributário cadastrado — rode `python seeds.py` antes de criar projetos.", "erro")
        return redirect(url_for("projetos.lista_projetos"))

    nome = (request.form.get("nome") or "").strip() or "Novo projeto"
    projeto = Projeto(empresa_id=empresa.id, nome=nome, status="Rascunho")
    session.add(projeto)
    session.flush()
    session.add(Premissa(projeto_id=projeto.id))
    session.add(
        ParametroProjeto(
            projeto_id=projeto.id,
            regime_tributario_id=regime_padrao.id,
            carga_tributaria_pct=Decimal("0"),
            encargos_pct=Decimal("0"),
            dias_uteis_mes=Decimal("22.00"),
            semanas_mes=Decimal("4.33"),
            horizonte_meses=24,
        )
    )
    session.commit()
    return redirect(url_for("projetos.capa", projeto_id=projeto.id))


@bp.route("/projetos/<int:projeto_id>/excluir", methods=["POST"])
def excluir_projeto(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    if projeto.snapshots:
        flash("Projeto tem snapshots/aprovações no histórico e não pode ser excluído.", "erro")
        return redirect(url_for("projetos.lista_projetos"))
    session.delete(projeto)
    session.commit()
    flash("Projeto excluído.", "info")
    return redirect(url_for("projetos.lista_projetos"))


# --------------------------------------------------------------------------
# Aba 1 — Capa/Identificação
# --------------------------------------------------------------------------
STATUS_VALORES = ("Rascunho", "Em análise", "Aprovado", "Reprovado")


@bp.route("/projetos/<int:projeto_id>/capa", methods=["GET", "POST"])
def capa(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)

    if request.method == "POST":
        projeto.nome = (request.form.get("nome") or "").strip()
        projeto.responsavel = (request.form.get("responsavel") or "").strip() or None
        projeto.area_departamento = (request.form.get("area_departamento") or "").strip() or None
        projeto.versao_documento = (request.form.get("versao_documento") or "").strip() or None
        projeto.data_elaboracao = _parse_data_opcional(request.form.get("data_elaboracao"))
        status = request.form.get("status")
        if status in STATUS_VALORES:
            projeto.status = status

        if not projeto.nome:
            flash("Informe o nome do projeto.", "erro")
        else:
            session.commit()
            flash("Identificação salva.", "ok")
        return redirect(url_for("projetos.capa", projeto_id=projeto.id))

    return render_template("capa.html", **_contexto(session, projeto, "capa", status_valores=STATUS_VALORES))


# --------------------------------------------------------------------------
# Aba 2 — Premissas
# --------------------------------------------------------------------------
@bp.route("/projetos/<int:projeto_id>/premissas", methods=["GET", "POST"])
def premissas(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)

    if request.method == "POST":
        if projeto.premissa is None:
            projeto.premissa = Premissa(projeto_id=projeto.id)
        projeto.premissa.justificativa = request.form.get("justificativa") or None
        projeto.premissa.melhorias_esperadas = request.form.get("melhorias_esperadas") or None
        projeto.premissa.resultado_qualitativo = request.form.get("resultado_qualitativo") or None
        session.commit()
        flash("Premissas salvas.", "ok")
        return redirect(url_for("projetos.premissas", projeto_id=projeto.id))

    return render_template("premissas.html", **_contexto(session, projeto, "premissas"))


@bp.route("/projetos/<int:projeto_id>/premissas/metas", methods=["POST"])
def adicionar_meta(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    try:
        valor_alvo = parse_decimal_pt_br(request.form.get("valor_alvo", "0"))
    except InvalidOperation:
        flash("Valor-alvo inválido.", "erro")
        return redirect(url_for("projetos.premissas", projeto_id=projeto.id))

    session.add(
        MetaQuantitativa(
            projeto_id=projeto.id,
            indicador=(request.form.get("indicador") or "").strip(),
            valor_alvo=valor_alvo,
            unidade=(request.form.get("unidade") or "").strip() or None,
            prazo_meses=_parse_int_opcional(request.form.get("prazo_meses")),
        )
    )
    session.commit()
    return redirect(url_for("projetos.premissas", projeto_id=projeto.id))


@bp.route("/projetos/<int:projeto_id>/premissas/metas/<int:meta_id>/excluir", methods=["POST"])
def excluir_meta(projeto_id: int, meta_id: int):
    session = get_session()
    meta = session.get(MetaQuantitativa, meta_id)
    if meta and meta.projeto_id == projeto_id:
        session.delete(meta)
        session.commit()
    return redirect(url_for("projetos.premissas", projeto_id=projeto_id))


# --------------------------------------------------------------------------
# Aba 3 — Entrada de Dados (parâmetros gerais + fontes de recurso)
# --------------------------------------------------------------------------
@bp.route("/projetos/<int:projeto_id>/entrada-dados", methods=["GET", "POST"])
def entrada_dados(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    regimes = session.query(RegimeTributario).filter_by(ativo=True).all()

    if request.method == "POST":
        try:
            carga = parse_percentual_pt_br(request.form.get("carga_tributaria_pct", "0"))
            encargos = parse_percentual_pt_br(request.form.get("encargos_pct", "0"))
            dias_uteis = parse_decimal_pt_br(request.form.get("dias_uteis_mes", "22"))
            semanas = parse_decimal_pt_br(request.form.get("semanas_mes", "4.33"))
            horizonte = int(request.form.get("horizonte_meses", "24"))
            regime_id = int(request.form.get("regime_tributario_id"))
        except (InvalidOperation, ValueError, TypeError):
            flash("Valores inválidos em Parâmetros gerais.", "erro")
            return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

        erro = validacoes.validar_carga_tributaria(carga)
        if erro:
            flash(erro, "erro")
            return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

        if projeto.parametro is None:
            projeto.parametro = ParametroProjeto(projeto_id=projeto.id)
        projeto.parametro.regime_tributario_id = regime_id
        projeto.parametro.carga_tributaria_pct = carga
        projeto.parametro.encargos_pct = encargos
        projeto.parametro.dias_uteis_mes = dias_uteis
        projeto.parametro.semanas_mes = semanas
        projeto.parametro.horizonte_meses = horizonte
        session.commit()
        flash("Parâmetros gerais salvos.", "ok")
        return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

    wacc = calcular_wacc(projeto.fontes_recurso)
    return render_template(
        "entrada_dados.html",
        **_contexto(session, projeto, "entrada-dados", regimes=regimes, wacc=wacc),
    )


@bp.route("/projetos/<int:projeto_id>/entrada-dados/fontes", methods=["POST"])
def adicionar_fonte(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    try:
        valor = parse_decimal_pt_br(request.form.get("valor", "0"))
        custo_aa = parse_percentual_pt_br(request.form.get("custo_aa_pct", "0"))
    except InvalidOperation:
        flash("Valores inválidos na fonte de recurso.", "erro")
        return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

    erro = validacoes.validar_valor_monetario(valor)
    if erro:
        flash(erro, "erro")
        return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

    session.add(
        FonteRecurso(
            projeto_id=projeto.id,
            tipo=request.form.get("tipo"),
            descricao=(request.form.get("descricao") or "").strip() or None,
            valor=valor,
            custo_aa_pct=custo_aa,
        )
    )
    session.commit()
    return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))


@bp.route("/projetos/<int:projeto_id>/entrada-dados/fontes/<int:fonte_id>/excluir", methods=["POST"])
def excluir_fonte(projeto_id: int, fonte_id: int):
    session = get_session()
    fonte = session.get(FonteRecurso, fonte_id)
    if fonte and fonte.projeto_id == projeto_id:
        session.delete(fonte)
        session.commit()
    return redirect(url_for("projetos.entrada_dados", projeto_id=projeto_id))


# --------------------------------------------------------------------------
# Aba 4 — Gastos (equipe + demais gastos)
# --------------------------------------------------------------------------
RECORRENCIA_VALORES = ("Até o fim do horizonte", "Com data de término")
TIPO_GASTO_VALORES = ("Único", "Recorrente")


@bp.route("/projetos/<int:projeto_id>/gastos")
def gastos(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    horizonte = projeto.parametro.horizonte_meses if projeto.parametro else 24
    encargos = projeto.parametro.encargos_pct if projeto.parametro else Decimal("0")

    categorias_existentes = sorted(
        {g.categoria.strip() for g in projeto.gastos if g.categoria and g.categoria.strip()}
    )

    return render_template(
        "gastos.html",
        **_contexto(
            session,
            projeto,
            "gastos",
            horizonte=horizonte,
            encargos=encargos,
            recorrencia_valores=RECORRENCIA_VALORES,
            tipo_gasto_valores=TIPO_GASTO_VALORES,
            categorias_existentes=categorias_existentes,
        ),
    )


@bp.route("/projetos/<int:projeto_id>/gastos/equipe", methods=["POST"])
def adicionar_membro(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    horizonte = projeto.parametro.horizonte_meses if projeto.parametro else 24
    try:
        salario = parse_decimal_pt_br(request.form.get("salario_bruto_mensal", "0"))
        beneficios = parse_decimal_pt_br(request.form.get("beneficios_mensais", "0") or "0")
        mes_inicio = int(request.form.get("mes_inicio"))
        recorrencia = request.form.get("recorrencia")
        mes_termino = _parse_int_opcional(request.form.get("mes_termino"))
    except (InvalidOperation, TypeError, ValueError):
        flash("Valores inválidos no membro de equipe.", "erro")
        return redirect(url_for("projetos.gastos", projeto_id=projeto.id))

    for erro in (
        validacoes.validar_valor_monetario(salario),
        validacoes.validar_valor_monetario(beneficios),
        validacoes.validar_mes_inicio(mes_inicio, horizonte),
        validacoes.validar_recorrencia_termino(recorrencia, mes_inicio, mes_termino),
    ):
        if erro:
            flash(erro, "erro")
            return redirect(url_for("projetos.gastos", projeto_id=projeto.id))

    if recorrencia != "Com data de término":
        mes_termino = None

    session.add(
        MembroEquipe(
            projeto_id=projeto.id,
            cargo_funcao=(request.form.get("cargo_funcao") or "").strip() or None,
            salario_bruto_mensal=salario,
            beneficios_mensais=beneficios,
            mes_inicio=mes_inicio,
            recorrencia=recorrencia,
            mes_termino=mes_termino,
        )
    )
    session.commit()
    return redirect(url_for("projetos.gastos", projeto_id=projeto.id))


@bp.route("/projetos/<int:projeto_id>/gastos/equipe/<int:membro_id>/excluir", methods=["POST"])
def excluir_membro(projeto_id: int, membro_id: int):
    session = get_session()
    membro = session.get(MembroEquipe, membro_id)
    if membro and membro.projeto_id == projeto_id:
        session.delete(membro)
        session.commit()
    return redirect(url_for("projetos.gastos", projeto_id=projeto_id))


@bp.route("/projetos/<int:projeto_id>/gastos/lista", methods=["POST"])
def adicionar_gasto(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    horizonte = projeto.parametro.horizonte_meses if projeto.parametro else 24
    try:
        valor = parse_decimal_pt_br(request.form.get("valor", "0"))
        mes_inicio = int(request.form.get("mes_inicio"))
        tipo = request.form.get("tipo")
        recorrencia = request.form.get("recorrencia") or None
        mes_termino = _parse_int_opcional(request.form.get("mes_termino"))
    except (InvalidOperation, TypeError, ValueError):
        flash("Valores inválidos no gasto.", "erro")
        return redirect(url_for("projetos.gastos", projeto_id=projeto.id))

    if tipo != TIPO_GASTO_VALORES[1]:  # "Único"
        recorrencia, mes_termino = None, None
    elif recorrencia != "Com data de término":
        mes_termino = None

    erros = [
        validacoes.validar_valor_monetario(valor),
        validacoes.validar_mes_inicio(mes_inicio, horizonte),
    ]
    if tipo == "Recorrente":
        erros.append(validacoes.validar_recorrencia_termino(recorrencia, mes_inicio, mes_termino))
    for erro in erros:
        if erro:
            flash(erro, "erro")
            return redirect(url_for("projetos.gastos", projeto_id=projeto.id))

    session.add(
        Gasto(
            projeto_id=projeto.id,
            descricao=(request.form.get("descricao") or "").strip(),
            categoria=(request.form.get("categoria") or "").strip() or None,
            valor=valor,
            tipo=tipo,
            mes_inicio=mes_inicio,
            recorrencia=recorrencia,
            mes_termino=mes_termino,
        )
    )
    session.commit()
    return redirect(url_for("projetos.gastos", projeto_id=projeto.id))


@bp.route("/projetos/<int:projeto_id>/gastos/lista/<int:gasto_id>/excluir", methods=["POST"])
def excluir_gasto(projeto_id: int, gasto_id: int):
    session = get_session()
    gasto = session.get(Gasto, gasto_id)
    if gasto and gasto.projeto_id == projeto_id:
        session.delete(gasto)
        session.commit()
    return redirect(url_for("projetos.gastos", projeto_id=projeto_id))


# --------------------------------------------------------------------------
# Aba 5 — Receitas
# --------------------------------------------------------------------------
BASE_VALORES = ("Diário", "Semanal", "Mensal")


@bp.route("/projetos/<int:projeto_id>/receitas", methods=["GET", "POST"])
def receitas(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    horizonte = projeto.parametro.horizonte_meses if projeto.parametro else 24
    dias_uteis = projeto.parametro.dias_uteis_mes if projeto.parametro else Decimal("22")
    semanas = projeto.parametro.semanas_mes if projeto.parametro else Decimal("4.33")

    if request.method == "POST":
        try:
            valor = parse_decimal_pt_br(request.form.get("valor", "0"))
            mes_inicio = int(request.form.get("mes_inicio"))
            base = request.form.get("base")
        except (InvalidOperation, TypeError, ValueError):
            flash("Valores inválidos na receita.", "erro")
            return redirect(url_for("projetos.receitas", projeto_id=projeto.id))

        for erro in (
            validacoes.validar_valor_monetario(valor),
            validacoes.validar_mes_inicio(mes_inicio, horizonte),
        ):
            if erro:
                flash(erro, "erro")
                return redirect(url_for("projetos.receitas", projeto_id=projeto.id))

        session.add(
            Receita(
                projeto_id=projeto.id,
                descricao=(request.form.get("descricao") or "").strip(),
                valor=valor,
                base=base,
                mes_inicio=mes_inicio,
            )
        )
        session.commit()
        return redirect(url_for("projetos.receitas", projeto_id=projeto.id))

    equivalencias = {}
    for r in projeto.receitas:
        mensal = receita_mensal_equivalente(r, dias_uteis, semanas)
        equivalencias[r.id] = {
            "diario": mensal / dias_uteis,
            "semanal": mensal / semanas,
            "mensal": mensal,
        }
    alerta_sem_receita = validacoes.alerta_projeto_sem_receita(projeto.receitas)
    return render_template(
        "receitas.html",
        **_contexto(
            session,
            projeto,
            "receitas",
            horizonte=horizonte,
            dias_uteis=dias_uteis,
            semanas=semanas,
            base_valores=BASE_VALORES,
            equivalencias=equivalencias,
            alerta_sem_receita=alerta_sem_receita,
        ),
    )


@bp.route("/projetos/<int:projeto_id>/receitas/<int:receita_id>/excluir", methods=["POST"])
def excluir_receita(projeto_id: int, receita_id: int):
    session = get_session()
    receita = session.get(Receita, receita_id)
    if receita and receita.projeto_id == projeto_id:
        session.delete(receita)
        session.commit()
    return redirect(url_for("projetos.receitas", projeto_id=projeto_id))


# --------------------------------------------------------------------------
# Aba 6 — Fluxo de Caixa (cálculo ao vivo, nada persistido)
# --------------------------------------------------------------------------
@bp.route("/projetos/<int:projeto_id>/fluxo-caixa")
def fluxo_caixa(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    if projeto.parametro is None:
        flash("Cadastre os parâmetros gerais na aba Entrada de Dados antes.", "erro")
        return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

    resultado = calcular_projeto(
        projeto.parametro, projeto.fontes_recurso, projeto.membros_equipe, projeto.gastos, projeto.receitas
    )
    total_aportado = sum((f.valor for f in projeto.fontes_recurso), Decimal("0"))
    alerta_caixa = validacoes.alerta_caixa_insuficiente(
        resultado.indicadores.necessidade_maxima_caixa, total_aportado
    )
    dados_grafico = montar_dados_grafico(resultado.fluxo_mensal)

    return render_template(
        "fluxo_caixa.html",
        **_contexto(
            session,
            projeto,
            "fluxo-caixa",
            fluxo=resultado.fluxo_mensal,
            indicadores=resultado.indicadores,
            total_aportado=total_aportado,
            alerta_caixa=alerta_caixa,
            dados_grafico=dados_grafico,
        ),
    )


# --------------------------------------------------------------------------
# Aba 7 — Indicadores + Resumo Executivo
# --------------------------------------------------------------------------
@bp.route("/projetos/<int:projeto_id>/indicadores")
def indicadores(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    if projeto.parametro is None:
        flash("Cadastre os parâmetros gerais na aba Entrada de Dados antes.", "erro")
        return redirect(url_for("projetos.entrada_dados", projeto_id=projeto.id))

    resultado = calcular_projeto(
        projeto.parametro, projeto.fontes_recurso, projeto.membros_equipe, projeto.gastos, projeto.receitas
    )
    snapshots = sorted(projeto.snapshots, key=lambda s: s.gerado_em, reverse=True)
    return render_template(
        "indicadores.html",
        **_contexto(
            session,
            projeto,
            "indicadores",
            indicadores=resultado.indicadores,
            aviso_eva=AVISO_EVA_APROXIMADO,
            snapshots=snapshots,
        ),
    )


@bp.route("/projetos/<int:projeto_id>/snapshot", methods=["POST"])
def criar_snapshot(projeto_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    try:
        snapshot = gerar_snapshot(session, projeto)
    except ValueError as exc:
        flash(str(exc), "erro")
        return redirect(url_for("projetos.indicadores", projeto_id=projeto.id))
    return redirect(url_for("projetos.resumo_executivo", projeto_id=projeto.id, snapshot_id=snapshot.id))


@bp.route("/projetos/<int:projeto_id>/resumo-executivo/<int:snapshot_id>")
def resumo_executivo(projeto_id: int, snapshot_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    snapshot = session.get(SnapshotIndicadores, snapshot_id)
    if snapshot is None or snapshot.projeto_id != projeto_id:
        abort(404)

    dados_grafico = montar_dados_grafico_de_snapshot(snapshot)
    total_aportado = sum((f.valor for f in projeto.fontes_recurso), Decimal("0"))
    return render_template(
        "resumo_executivo.html",
        **_contexto(
            session,
            projeto,
            "indicadores",
            snapshot=snapshot,
            dados_grafico=dados_grafico,
            aviso_eva=AVISO_EVA_APROXIMADO,
            total_aportado=total_aportado,
            decisao_valores=("Aprovado", "Reprovado", "Revisar"),
        ),
    )


def montar_dados_grafico_de_snapshot(snapshot: SnapshotIndicadores) -> dict:
    linhas = sorted(snapshot.fluxos_mensais, key=lambda l: l.mes)
    return {
        "meses": [l.mes for l in linhas],
        "entradas": [float(l.receita_bruta) for l in linhas],
        "saidas": [float(-l.total_saidas) for l in linhas],
        "fluxo_acumulado": [float(l.fluxo_acumulado) for l in linhas],
    }


@bp.route("/projetos/<int:projeto_id>/resumo-executivo/<int:snapshot_id>/aprovacao", methods=["POST"])
def registrar_aprovacao(projeto_id: int, snapshot_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    snapshot = session.get(SnapshotIndicadores, snapshot_id)
    if snapshot is None or snapshot.projeto_id != projeto_id:
        abort(404)

    decisao = request.form.get("decisao")
    if decisao not in ("Aprovado", "Reprovado", "Revisar"):
        flash("Decisão inválida.", "erro")
        return redirect(url_for("projetos.resumo_executivo", projeto_id=projeto_id, snapshot_id=snapshot_id))

    session.add(
        Aprovacao(
            projeto_id=projeto.id,
            snapshot_id=snapshot.id,
            decisao=decisao,
            aprovado_por=(request.form.get("aprovado_por") or "").strip() or None,
            data_decisao=_parse_data_opcional(request.form.get("data_decisao")) or date.today(),
            observacoes=request.form.get("observacoes") or None,
        )
    )
    if decisao == "Aprovado":
        projeto.status = "Aprovado"
    elif decisao == "Reprovado":
        projeto.status = "Reprovado"
    else:
        projeto.status = "Em análise"
    session.commit()
    flash("Decisão registrada.", "ok")
    return redirect(url_for("projetos.resumo_executivo", projeto_id=projeto_id, snapshot_id=snapshot_id))


@bp.route("/projetos/<int:projeto_id>/resumo-executivo/<int:snapshot_id>/pdf")
def resumo_executivo_pdf(projeto_id: int, snapshot_id: int):
    session = get_session()
    projeto = _projeto_ou_404(session, projeto_id)
    snapshot = session.get(SnapshotIndicadores, snapshot_id)
    if snapshot is None or snapshot.projeto_id != projeto_id:
        abort(404)

    from app.reports.resumo_executivo import gerar_pdf_resumo_executivo

    empresa = _empresa(session)
    pdf_bytes = gerar_pdf_resumo_executivo(projeto, snapshot, empresa)
    nome_arquivo = f"resumo_executivo_{projeto.id}_snapshot_{snapshot.id}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name=nome_arquivo,
    )
