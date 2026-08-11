# ESPECIFICAÇÃO TÉCNICA — SISTEMA DE PADRONIZAÇÃO DE NOVOS PROJETOS

**Cliente:** Macrogestão Consultoria e Ensino Ltda
**Objetivo:** implementar em Python o sistema de avaliação e padronização de novos projetos empresariais, replicando e evoluindo a ferramenta Excel existente.
**Público desta especificação:** IA/desenvolvedor responsável pela implementação.
**Versão:** 1.3 — 13/07/2026

**Alterações da v1.3 (em relação à v1.2 de 13/07/2026):**
1. **Logomarca — variante para fundo escuro:** recebida a arte `logo_macrogestao_fundo_preto.png` (wordmark branco sobre preto). Telas e cabeçalhos de **fundo preto** passam a usar obrigatoriamente esta variante; fundos claros seguem com a versão de fundo branco. Regras na seção 6.2; novo campo `logo_path_fundo_escuro` em `empresa_config` (seção 3.3).

**Alterações da v1.2 (em relação à v1.1 de 13/07/2026):**
1. **Regime tributário:** seed da tabela `regime_tributario` passa a incluir **"Lucro Presumido"** (seção 3.2).
2. **Logomarca:** recebida a arte oficial com **fundo branco** (`logo_macrogestao_fundo_branco.jpg`, 1600×398 px) — a pendência de asset da v1.1 está **ENCERRADA**; regras de uso atualizadas na seção 6.2.
3. **Categoria de gasto:** deixa de ser lista fechada (tabela de domínio + dropdown) e passa a ser **campo de preenchimento livre** definido pelo usuário (seções 3.2, 3.4, 6.4 e 8).
4. **Porte do projeto:** conceito **removido** do sistema — eliminadas a tabela `faixa_porte`, o cálculo de porte e o badge da tela de identificação.
5. **Impressão do Resumo Executivo:** novas regras obrigatórias — **PDF em A4**, bloco de **assinaturas** (responsável pelo projeto e gestão da empresa), logomarca oficial no cabeçalho e **gráfico nunca cortado entre páginas** (nova seção 6.7).

**Alterações da v1.1 (em relação à v1.0 de 10/07/2026):** tipografia Century Gothic mínimo 11 pt (6.5); rodapé de impressão de 8 pt para 11 pt (6.3); regras de layout e usabilidade (6.6); desmembramento da tela de entrada de dados — 7 abas (6.4).

---

## 1. VISÃO GERAL

Sistema para cadastro, avaliação financeira e aprovação de novos projetos de qualquer porte. O usuário informa premissas, gastos, equipe, fontes de recursos e receitas estimadas; o sistema calcula fluxo de caixa de 24 meses, payback, ROI, VPL, TIR e EVA aproximado, e gera um Resumo Executivo imprimível para decisão.

Princípios obrigatórios de arquitetura:

1. **Separação em camadas**: modelos (ORM) → serviços de cálculo → apresentação. Nenhuma regra de cálculo pode ficar embutida na camada de tela.
2. **Extensibilidade por dados, não por código**: regimes tributários ficam em tabela de domínio (lookup), nunca hardcoded. Categorias de gasto são texto livre informado pelo usuário (v1.2 — ver seção 3.4).
3. **Migrações versionadas** (Alembic) desde o primeiro dia, para que mudanças futuras de estrutura sejam incrementais e reversíveis.
4. **Cálculos determinísticos e testáveis**: todo indicador deve ter teste unitário com valores de referência (fornecidos na seção 7.8).

---

## 2. STACK RECOMENDADA

| Camada | Tecnologia | Observação |
|---|---|---|
| Linguagem | Python 3.12+ | — |
| ORM | SQLAlchemy 2.x | Modelos declarativos |
| Migrações | Alembic | Obrigatório |
| Banco de dados | SQLite (mono-usuário) ou PostgreSQL (multiusuário) | O código deve ser agnóstico — usar apenas recursos suportados por ambos |
| Interface | Flask ou FastAPI + Jinja2 (web) — alternativa desktop: PySide6 | Web recomendado pela facilidade de impressão via CSS `@media print` |
| Gráficos | Plotly (web) ou matplotlib | Gráfico combinado barras + linha |
| PDF | WeasyPrint ou reportlab | Para o Resumo Executivo |
| Formatação numérica | `babel` (locale `pt_BR`) | Ver seção 8 |
| Cálculo TIR | `numpy_financial.irr` | Não reimplementar manualmente |

---

## 3. MODELO DE DADOS (DER)

### 3.1 Diagrama entidade-relacionamento

```mermaid
erDiagram
    EMPRESA_CONFIG ||--o{ PROJETO : "possui"
    PROJETO ||--|| PREMISSA : "tem"
    PROJETO ||--|| PARAMETRO_PROJETO : "tem"
    PROJETO ||--o{ META_QUANTITATIVA : "tem"
    PROJETO ||--o{ FONTE_RECURSO : "tem"
    PROJETO ||--o{ MEMBRO_EQUIPE : "tem"
    PROJETO ||--o{ GASTO : "tem"
    PROJETO ||--o{ RECEITA : "tem"
    PROJETO ||--o{ SNAPSHOT_INDICADORES : "gera"
    PROJETO ||--o{ APROVACAO : "recebe"
    REGIME_TRIBUTARIO ||--o{ PARAMETRO_PROJETO : "define"
    SNAPSHOT_INDICADORES ||--o{ FLUXO_MENSAL : "detalha"
```

### 3.2 Tabelas de domínio (lookup — extensíveis sem alterar código)

**`regime_tributario`**

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| nome | VARCHAR(60) UNIQUE | Seed: "Simples Nacional", "Lucro Presumido", "Lucro Real" |
| observacao_fiscal | TEXT | Texto de alerta exibido junto ao campo de carga tributária (ver seção 6.2) |
| ativo | BOOLEAN default TRUE | Desativação lógica, nunca DELETE |

Obs. (v1.2): a antiga tabela de domínio `categoria_gasto` foi **eliminada** — a categoria do gasto passa a ser campo de texto livre na própria tabela `gasto` (seção 3.4). A antiga tabela `faixa_porte` também foi **eliminada** — o conceito de porte do projeto foi removido do sistema.

### 3.3 Tabelas de configuração e cadastro

**`empresa_config`** (registro único ou por empresa, se multiempresa no futuro)

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| razao_social | VARCHAR(120) | — |
| logo_path | VARCHAR(255) | Caminho/URL da logomarca padrão (versão de **fundo branco**), exibida em cabeçalhos claros de telas e relatórios |
| logo_path_fundo_escuro | VARCHAR(255) NULL | (v1.3) Caminho/URL da variante para **fundo preto** (`logo_macrogestao_fundo_preto.png`). Usada obrigatoriamente quando o cabeçalho/área tiver fundo preto; se NULL, exibir fallback textual (razão social em branco) — nunca a versão de fundo branco sobre fundo escuro |
| cor_primaria_hex | CHAR(7) default `#F5B219` | Amarelo oficial extraído da logomarca (seção 6.1) — v1.1 corrige o default `#FFC000` da v1.0 |
| rodape_impressao | VARCHAR(200) default `Desenvolvido por: Macrogestão Consultoria e Ensino Ltda` | Texto fixo do rodapé de impressão (seção 6.3) |

**`projeto`**

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| empresa_id | FK → empresa_config | — |
| nome | VARCHAR(150) NOT NULL | — |
| responsavel | VARCHAR(100) | — |
| area_departamento | VARCHAR(100) | — |
| data_elaboracao | DATE | — |
| versao_documento | VARCHAR(20) | ex.: "v1.0" |
| status | VARCHAR(20) default "Rascunho" | Rascunho / Em análise / Aprovado / Reprovado |
| criado_em / atualizado_em | TIMESTAMP | Auditoria |

**`premissa`** (1:1 com projeto)

| Coluna | Tipo |
|---|---|
| id | INTEGER PK |
| projeto_id | FK UNIQUE → projeto |
| justificativa | TEXT |
| melhorias_esperadas | TEXT |
| resultado_qualitativo | TEXT |

**`meta_quantitativa`** (1:N)

| Coluna | Tipo |
|---|---|
| id | INTEGER PK |
| projeto_id | FK → projeto |
| indicador | VARCHAR(120) |
| valor_alvo | NUMERIC(15,2) |
| unidade | VARCHAR(30) |
| prazo_meses | INTEGER |

**`parametro_projeto`** (1:1 — parâmetros de cálculo, versionáveis por projeto)

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| projeto_id | FK UNIQUE → projeto | — |
| regime_tributario_id | FK → regime_tributario | — |
| carga_tributaria_pct | NUMERIC(7,4) | Fração (0,0850 = 8,50%). Incide sobre receita bruta em todo o fluxo |
| encargos_pct | NUMERIC(7,4) | Fração sobre salário bruto |
| dias_uteis_mes | NUMERIC(5,2) default 22,00 | Conversor de receita |
| semanas_mes | NUMERIC(5,2) default 4,33 | Conversor de receita |
| horizonte_meses | INTEGER default 24 | Manter parametrizado — hoje 24, mas o código NÃO pode assumir 24 fixo |

### 3.4 Tabelas de movimento (entradas do usuário)

**`fonte_recurso`** (1:N — aportes; NÃO são receita operacional)

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| projeto_id | FK → projeto | — |
| tipo | VARCHAR(20) | Enum: "Próprio" / "Terceiros" |
| descricao | VARCHAR(120) | ex.: "Aporte sócios", "Financiamento banco X" |
| valor | NUMERIC(15,2) | ≥ 0 |
| custo_aa_pct | NUMERIC(7,4) | Custo de oportunidade (próprio) ou taxa efetiva (terceiros), fração a.a. |

**`membro_equipe`** (1:N)

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| projeto_id | FK → projeto | — |
| cargo_funcao | VARCHAR(100) | — |
| salario_bruto_mensal | NUMERIC(15,2) | ≥ 0 |
| beneficios_mensais | NUMERIC(15,2) | ≥ 0 (VT, VR, plano de saúde etc.) |
| mes_inicio | INTEGER | 1 ≤ x ≤ horizonte |
| recorrencia | VARCHAR(30) | Enum: "Até o fim do horizonte" / "Com data de término" |
| mes_termino | INTEGER NULL | Obrigatório e ≥ mes_inicio quando recorrencia = "Com data de término"; NULL caso contrário |

**Custo mensal calculado (nunca gravado):** `salario_bruto_mensal × (1 + encargos_pct) + beneficios_mensais`

**`gasto`** (1:N — demais gastos)

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| projeto_id | FK → projeto | — |
| descricao | VARCHAR(150) | — |
| categoria | VARCHAR(60) | **Texto livre** (v1.2), definido pelo usuário. Normalizar com `trim`; comparações de agrupamento em relatórios são case-insensitive. A tela pode oferecer **autocomplete** com as categorias já usadas no projeto/empresa (`SELECT DISTINCT categoria`), como sugestão — nunca como restrição |
| valor | NUMERIC(15,2) | ≥ 0 |
| tipo | VARCHAR(15) | Enum: "Único" / "Recorrente" |
| mes_inicio | INTEGER | 1 ≤ x ≤ horizonte |
| recorrencia | VARCHAR(30) NULL | Só quando tipo = "Recorrente": "Até o fim do horizonte" / "Com data de término" |
| mes_termino | INTEGER NULL | Obrigatório e ≥ mes_inicio quando recorrencia = "Com data de término" |

**`receita`** (1:N — faturamento do projeto)

| Coluna | Tipo | Regras |
|---|---|---|
| id | INTEGER PK | — |
| projeto_id | FK → projeto | — |
| descricao | VARCHAR(150) | — |
| valor | NUMERIC(15,2) | ≥ 0 |
| base | VARCHAR(10) | Enum: "Diário" / "Semanal" / "Mensal" |
| mes_inicio | INTEGER | 1 ≤ x ≤ horizonte |

**Conversão para base mensal (calculada):**
- Diário → `valor × dias_uteis_mes`
- Semanal → `valor × semanas_mes`
- Mensal → `valor`

A tela deve exibir as três equivalências (diária, semanal, mensal) em tempo real ao digitar.

### 3.5 Tabelas de resultado (calculadas e versionadas)

Os cálculos são sempre executados pela camada de serviço a partir dos dados de entrada. Para auditoria e histórico de decisão, cada "congelamento" gera um snapshot:

**`snapshot_indicadores`**

| Coluna | Tipo |
|---|---|
| id | INTEGER PK |
| projeto_id | FK → projeto |
| gerado_em | TIMESTAMP |
| investimento_total | NUMERIC(15,2) |
| receita_bruta_total | NUMERIC(15,2) |
| impostos_totais | NUMERIC(15,2) |
| resultado_acumulado | NUMERIC(15,2) |
| payback_simples_meses | NUMERIC(6,2) NULL — NULL = não atinge |
| payback_descontado_meses | NUMERIC(6,2) NULL |
| roi_12m / roi_24m | NUMERIC(9,4) |
| wacc_aa | NUMERIC(7,4) |
| vpl | NUMERIC(15,2) |
| tir_mensal / tir_anual | NUMERIC(9,4) NULL — NULL = indeterminada |
| nopat_anual_aprox | NUMERIC(15,2) |
| eva_anual_aprox | NUMERIC(15,2) |
| necessidade_maxima_caixa | NUMERIC(15,2) |
| capital_suficiente | BOOLEAN |

**`fluxo_mensal`** (detalhe do snapshot, 1 linha por mês)

| Coluna | Tipo |
|---|---|
| id | INTEGER PK |
| snapshot_id | FK → snapshot_indicadores |
| mes | INTEGER (1..horizonte) |
| receita_bruta | NUMERIC(15,2) |
| impostos | NUMERIC(15,2) |
| receita_liquida | NUMERIC(15,2) |
| custo_equipe | NUMERIC(15,2) |
| demais_gastos | NUMERIC(15,2) |
| total_saidas | NUMERIC(15,2) |
| fluxo_liquido | NUMERIC(15,2) |
| fluxo_acumulado | NUMERIC(15,2) |
| fluxo_descontado | NUMERIC(15,2) |
| acumulado_descontado | NUMERIC(15,2) |

**`aprovacao`**

| Coluna | Tipo |
|---|---|
| id | INTEGER PK |
| projeto_id | FK → projeto |
| snapshot_id | FK → snapshot_indicadores (a decisão referencia números congelados) |
| decisao | VARCHAR(15): "Aprovado" / "Reprovado" / "Revisar" |
| aprovado_por | VARCHAR(100) |
| data_decisao | DATE |
| observacoes | TEXT |

### 3.6 Integridade e índices

- FKs com `ON DELETE CASCADE` de projeto para filhos de entrada (premissa, metas, fontes, equipe, gastos, receitas). Snapshots e aprovações com `ON DELETE RESTRICT` (histórico não se apaga em cascata).
- Índices: `projeto_id` em todas as tabelas filhas; `(snapshot_id, mes)` UNIQUE em `fluxo_mensal`.
- Enums implementados como CHECK constraints (portáveis entre SQLite e PostgreSQL) — não usar tipo ENUM nativo.

---

## 4. CAMADA DE SERVIÇOS — REGRAS DE CÁLCULO

Implementar como módulo `services/calculo_financeiro.py`, funções puras que recebem os objetos do projeto e retornam dataclasses. Usar `Decimal` para valores monetários; `float` só na TIR.

### 4.1 WACC

```
total = Σ fonte.valor
wacc_aa = Σ(fonte.valor × fonte.custo_aa_pct) / total   (0 se total = 0)
wacc_mensal = (1 + wacc_aa) ** (1/12) − 1
```

### 4.2 Fluxo mensal (para cada mês m de 1 a horizonte)

```
receita_bruta(m)  = Σ receitas convertidas p/ mensal, onde mes_inicio ≤ m
impostos(m)       = receita_bruta(m) × carga_tributaria_pct
receita_liquida(m)= receita_bruta(m) − impostos(m)

ativo_recorrente(item, m) =
    mes_inicio ≤ m E (
        recorrencia = "Até o fim do horizonte"
        OU (recorrencia = "Com data de término" E mes_termino ≥ m)
    )

custo_equipe(m)   = Σ [salario × (1+encargos) + beneficios] p/ membros ativos em m
demais_gastos(m)  = Σ gastos únicos com mes_inicio = m
                  + Σ gastos recorrentes ativos em m
total_saidas(m)   = impostos(m) + custo_equipe(m) + demais_gastos(m)
fluxo_liquido(m)  = receita_bruta(m) − total_saidas(m)
fluxo_acumulado(m)= fluxo_acumulado(m−1) + fluxo_liquido(m)
fluxo_descontado(m) = fluxo_liquido(m) / (1 + wacc_mensal) ** m
acumulado_descontado(m) = análogo
```

### 4.3 Indicadores

```
investimento_total = Σ custo_equipe + Σ demais_gastos (impostos FORA do denominador)
payback_simples: k = nº de meses com fluxo_acumulado < 0
    se k = horizonte → não atinge (NULL)
    se k = 0 → 0
    senão → k + |fluxo_acumulado(k)| / fluxo_liquido(k+1)   (se divisor ≤ 0 → indeterminado)
payback_descontado: mesma lógica sobre acumulado_descontado / fluxo_descontado
roi(n) = fluxo_acumulado(n) / [Σ custo_equipe(1..n) + Σ demais_gastos(1..n)]
vpl = Σ fluxo_descontado(1..horizonte)
tir_mensal = numpy_financial.irr(fluxos)  → NULL se não convergir/sem troca de sinal
tir_anual = (1 + tir_mensal) ** 12 − 1
necessidade_maxima_caixa = max(0, −min(fluxo_acumulado))
capital_suficiente = necessidade_maxima_caixa ≤ Σ fontes.valor
```

### 4.4 EVA — APROXIMADO (mensagem obrigatória)

```
nopat_anual_aprox = fluxo_acumulado(horizonte) / (horizonte / 12)
encargo_capital   = capital_total_aportado × wacc_aa
eva_anual_aprox   = nopat_anual_aprox − encargo_capital
```

**Regra de interface inegociável:** onde quer que o EVA seja exibido (tela de indicadores, resumo executivo, PDF), exibir junto o aviso:

> "⚠ EVA APROXIMADO — cálculo gerencial simplificado. O NOPAT foi aproximado pela média anual do fluxo operacional do projeto (já líquido da carga tributária informada), sem DRE completa (depreciação, IRPJ/CSLL efetivos, ajustes contábeis). Apoia a decisão de investimento; NÃO substitui apuração contábil formal. Valide com o contador."

### 4.5 Regra conceitual crítica

**Aportes (fonte_recurso) jamais entram no fluxo operacional como receita.** Servem apenas para (a) verificação de suficiência de caixa e (b) WACC/EVA. Qualquer implementação que some aportes à receita está ERRADA e distorce payback e ROI.

---

## 5. VALIDAÇÕES DE ENTRADA

| Regra | Mensagem ao usuário |
|---|---|
| Valores monetários ≥ 0 | "Informe um valor maior ou igual a zero" |
| 1 ≤ mes_inicio ≤ horizonte | "Mês de início deve estar entre 1 e {horizonte}" |
| mes_termino ≥ mes_inicio quando recorrência com término | "Mês de término não pode ser anterior ao início" |
| mes_termino obrigatório se recorrência = "Com data de término" | "Informe o mês de término" |
| carga_tributaria_pct entre 0 e 1 (entrada em % na tela, armazenada como fração) | "Informe o percentual entre 0% e 100%" |
| Projeto sem nenhuma receita | Alerta não bloqueante: "Projeto sem receita estimada — indicadores de retorno ficarão indisponíveis" |
| Necessidade de caixa > aportes | Alerta destacado (não bloqueante): "Capital aportado insuficiente para a necessidade de caixa" |

---

## 6. INTERFACE — IDENTIDADE VISUAL E IMPRESSÃO

### 6.1 Paleta de cores (pontos principais SOMENTE nestas cores)

Cores extraídas por análise de pixels dos arquivos oficiais da logomarca — não são estimativas. A nova arte oficial com fundo branco (`logo_macrogestao_fundo_branco.jpg`, v1.2) foi verificada e **confirma o mesmo amarelo `#F5B219`** — a paleta permanece válida sem alterações:

| Papel | Cor | Hex (oficial, extraído da logo) |
|---|---|---|
| Amarelo da logomarca | Destaques, botões primários, células de entrada, linhas de total | `#F5B219` |
| Preto | Textos, títulos, valores, fundo da logo original | `#000000` |
| Cinza claro (divisor da logo) | Bordas, linhas de separação leves | `#CFCFCF` |
| Branco | Texto sobre fundo escuro (reproduz o "CONSULTORIA E ENSINO" da marca) | `#FFFFFF` |
| Cinza escuro (derivado — não está na logo) | Cabeçalhos de seção, bordas fortes | `#595959` |
| Cinza médio (derivado — não está na logo) | Textos secundários, notas | `#7F7F7F` |
| Cinza claro de fundo (derivado — não está na logo) | Fundos de tabela, zebra, cabeçalhos de coluna | `#D9D9D9` / `#F2F2F2` |
| Exceções funcionais | Verde/vermelho APENAS para status OK/alerta de caixa e valores negativos | uso mínimo |

Os tons de cinza "derivados" (`#595959`, `#7F7F7F`, `#D9D9D9`, `#F2F2F2`) não vêm da logo — são cinzas neutros de escala de interface, compatíveis com o `#CFCFCF` da marca. Se a Macrogestão tiver um manual de marca com cinzas oficiais, substituir por eles.

Definir tudo em um único arquivo de tema (`theme.py` ou CSS custom properties, ex. `--brand-yellow: #F5B219;`) para troca centralizada — nenhuma cor deve ser hardcoded em templates individuais.

### 6.2 Cabeçalho (todas as telas e relatórios)

- Área reservada no canto superior esquerdo para a **logomarca da empresa**, altura padrão 48 px em tela e 1,5 cm em impressão, com fallback textual (razão social, na cor de contraste do fundo) se o arquivo não existir.
- Ao lado da logo: nome do projeto e status.
- **Assets oficiais (v1.3) — dois arquivos, selecionados pelo fundo:**

| Variante | Arquivo | Especificação verificada (análise de pixels) | Uso obrigatório |
|---|---|---|---|
| Fundo claro (padrão) | `logo_macrogestao_fundo_branco.jpg` → `empresa_config.logo_path` | 1600×398 px (proporção ≈ 4:1), JPEG RGB, fundo branco puro (255,255,255), wordmark preto, amarelo `#F5B219` | Cabeçalhos e áreas de fundo branco/claro (`#FFFFFF` / `#F2F2F2`) — inclui o PDF do Resumo Executivo (seção 6.7) |
| Fundo preto | `logo_macrogestao_fundo_preto.png` → `empresa_config.logo_path_fundo_escuro` | 2172×724 px (proporção ≈ 3:1), PNG RGB **sem alpha**, fundo preto sólido (0,0,0), wordmark branco, amarelo ≈ `#F5B219` | Telas e cabeçalhos com **fundo preto `#000000`** |

- **Regra de seleção (inegociável):** o template decide a variante pelo fundo da área onde a logo será exibida — fundo claro → variante de fundo branco; fundo preto → variante de fundo preto. É **proibido** cruzar as variantes (bloco branco sobre barra preta, ou wordmark preto ilegível sobre fundo escuro).
- **Restrições técnicas de cada arquivo (nenhum dos dois tem canal alpha):**
  1. A variante de fundo branco só se funde a fundos **brancos**; a de fundo preto só se funde a fundos **pretos puros `#000000`** — sobre cinza escuro (`#595959`) o retângulo preto do arquivo ficaria aparente. Se algum cabeçalho usar cinza escuro, ou usar preto `#000000` na barra, ou solicitar variante com alpha real à origem da marca.
  2. Na build, converter o JPEG da variante clara para **PNG** sem alteração visual (evita artefatos de recompressão em redimensionamentos). A variante escura já é PNG.
  3. **Atenção à proporção distinta:** a variante clara é ≈ 4:1 e a escura é ≈ 3:1. O cabeçalho deve dimensionar pela **altura fixa** (48 px tela / 1,5 cm impressão) deixando a largura seguir a proporção natural de cada arquivo — nunca fixar largura igual para as duas nem distorcer.
  4. Versões anteriores (`macrogestao_logo4-01.png` e o `logo_macrogestao.png` de wordmark quase preto) permanecem **descontinuadas** — não usar.

### 6.3 Rodapé de impressão (obrigatório)

Toda página impressa ou exportada em PDF — sem exceção — deve conter no rodapé, centralizado, em cinza médio, **Century Gothic 11 pt** (mínimo tipográfico da seção 6.5 — o antigo 8 pt da v1.0 fica revogado):

> **Desenvolvido por: Macrogestão Consultoria e Ensino Ltda**

Implementação web: CSS `@media print` com `position: fixed; bottom: 0` ou `@page { @bottom-center }` (WeasyPrint suporta `@page`). Implementação reportlab: `onPage` callback em todas as páginas. O texto vem de `empresa_config.rodape_impressao`.

### 6.4 Telas — 7 abas (v1.1: a antiga "Entrada de Dados" foi desmembrada)

Motivo do desmembramento: com o mínimo tipográfico de 11 pt e as regras de espaçamento da seção 6.6, os quatro blocos da antiga aba 3 não cabem com conforto em uma única tela. Os **gastos** (equipe + demais gastos) ganham aba própria.

1. **Capa/Identificação** — cadastro do projeto (v1.2: sem badge/classificação de porte — conceito removido).
2. **Premissas** — campos de texto longos + tabela de metas quantitativas.
3. **Entrada de Dados** — dois blocos: Parâmetros gerais (regime com dropdown + carga tributária com o alerta fiscal da tabela `regime_tributario`) e Fontes de recursos (com WACC calculado ao vivo).
4. **Gastos** *(nova aba)* — dois blocos: Equipe (custo mensal total calculado ao vivo por linha, conforme fórmula da seção 3.4) e Demais gastos (grade com N linhas, categoria em **campo de texto livre com autocomplete sugestivo** — v1.2, seção 3.4 —, tipo Único/Recorrente com campos condicionais de recorrência **sempre visíveis quando aplicáveis** — nunca escondidos por falta de espaço).
5. **Receitas** — grade de receitas com as equivalências diária/semanal/mensal calculadas ao vivo ao digitar (seção 3.4). Alerta não bloqueante de projeto sem receita (seção 5).
6. **Fluxo de Caixa** — tabela 24 meses (linhas da seção 4.2) + gráfico combinado: barras de entradas e saídas, linha de fluxo acumulado em eixo secundário. Bloco de verificação de suficiência de caixa.
7. **Indicadores + Resumo Executivo** — bloco básico (payback, ROI, resultado), bloco "Análise Avançada" (VPL, TIR, payback descontado, EVA com a mensagem obrigatória da seção 4.4) e, em sub-rota própria de impressão, o **Resumo Executivo**: documento imprimível em A4 com identificação, síntese das premissas, números-chave, gráfico, verificação de caixa, bloco de aprovação (grava em `aprovacao` referenciando um snapshot congelado) e **bloco de assinaturas** (responsável pelo projeto e gestão da empresa) — regras completas de impressão na **seção 6.7**.

Obs.: se durante a implementação o item 7 ficar visualmente carregado, é permitido separar "Resumo Executivo" em aba 8 — a navegação por abas deve ser gerada dinamicamente a partir de uma lista de rotas, de modo que incluir/reordenar abas não exija refatoração.

### 6.5 Tipografia — REGRA OBRIGATÓRIA (v1.1)

| Item | Regra |
|---|---|
| Família padrão | **Century Gothic** em todo o sistema: telas, tabelas, formulários, gráficos, relatórios e PDFs |
| Tamanho mínimo | **11 pt** — nenhum texto do sistema pode ser menor, incluindo notas, legendas de gráfico, rótulos de eixo, rodapés e avisos fiscais |
| Hierarquia sugerida | Corpo/células/inputs: 11 pt · rótulos de campo: 11 pt · subtítulos de bloco: 13 pt · títulos de tela: 16–18 pt · números-chave do Resumo Executivo: 20–24 pt |
| Pilha de fallback (CSS) | `font-family: "Century Gothic", "CenturyGothic", "URW Gothic", "Questrial", "Didact Gothic", sans-serif;` |
| Centralização | Definida uma única vez no arquivo de tema (`theme.css` / `theme.py`), junto com a paleta da seção 6.1 — nenhum template define fonte por conta própria |

**Alerta de licenciamento (pendência de asset):** Century Gothic é fonte proprietária (Monotype), distribuída com Microsoft Office — **não** está disponível por padrão em servidores Linux nem no WeasyPrint. Consequências práticas:

1. **Web:** usuários com Office/Windows verão Century Gothic nativamente; demais verão o fallback. Para garantia total, é preciso licenciar o webfont ou aceitar o fallback geométrico (Questrial/Didact Gothic são visualmente próximos e de licença livre).
2. **PDF (WeasyPrint/reportlab):** a fonte precisa ser **embarcada** — registrar os arquivos `.ttf` (regular, bold, italic) via `@font-face` (WeasyPrint) ou `pdfmetrics.registerFont` (reportlab). Sem os `.ttf`, o PDF sairá no fallback.
3. **Ação:** obter os arquivos `GOTHIC.TTF`, `GOTHICB.TTF`, `GOTHICI.TTF` de instalação licenciada do Office da Macrogestão (ou adquirir licença) e versioná-los em `app/web/static/fonts/` **antes** do desenvolvimento dos relatórios. Verificar com o responsável se a licença do Office cobre embed em PDF distribuído — em caso de dúvida, usar o fallback livre nos PDFs.

### 6.6 Layout de página e usabilidade — REGRAS OBRIGATÓRIAS (v1.1)

Princípio: **nenhum campo pode ficar oculto, cortado ou inacessível por falta de espaço**, em nenhuma resolução suportada. Espaço de digitação, leitura e conferência tem prioridade sobre densidade de informação.

**Dimensões mínimas de interação (com fonte 11 pt):**

| Elemento | Regra mínima |
|---|---|
| Inputs de texto/número | Altura ≥ 40 px, padding interno ≥ 8 px, largura suficiente para `R$ 999.999.999,99` sem truncar |
| Textareas (premissas, justificativas, observações) | ≥ 5 linhas visíveis, redimensionáveis pelo usuário (`resize: vertical`), sem limite oculto de caracteres — se houver limite, exibir contador |
| Dropdowns | Mesma altura dos inputs; lista aberta com rolagem própria a partir de 8 opções |
| Botões primários | Altura ≥ 40 px |
| Espaçamento vertical entre campos | ≥ 12 px; entre blocos ≥ 32 px, com título de bloco destacado |
| Linhas de tabela de digitação | Altura ≥ 44 px (conforto de clique/toque e leitura a 11 pt) |

**Rolagem (obrigatória, mas confortável):**

1. Cada **grade de digitação** (fontes, equipe, gastos, receitas, metas) fica em contêiner próprio com `max-height` ≈ 55–60% da altura útil da janela e **rolagem vertical interna**, mantendo o **cabeçalho de colunas fixo** (`position: sticky; top: 0`). Os botões "adicionar linha" e os totais do bloco ficam **fora** da área rolável — sempre visíveis.
2. A tabela de **Fluxo de Caixa (24+ meses)** tem **rolagem horizontal** com a **primeira coluna (nome da linha) congelada** (`position: sticky; left: 0`) e cabeçalho de meses fixo no topo. Nunca comprimir 24 colunas para caber sem rolagem — a largura mínima de coluna deve acomodar `R$ 999.999,99` a 11 pt.
3. A página inteira também rola verticalmente; contêineres internos nunca podem criar rolagem aninhada confusa (máximo 1 nível de rolagem interna por bloco).
4. Barras de rolagem sempre visíveis quando houver conteúdo excedente (não usar `overflow: hidden` em áreas de dados) e com área de arrasto ≥ 10 px.

**Visibilidade condicional sem ocultação por espaço:** campos condicionais (ex.: `mes_termino` quando recorrência = "Com data de término") aparecem/desaparecem por regra de negócio, nunca por falta de espaço — o layout da linha deve **reservar a coluna** desses campos para a grade não "pular".

**Resolução de referência:** desktop ≥ 1366×768 (alvo de design 1600×900). Abaixo disso, os blocos empilham verticalmente (uma coluna) — jamais encolher fonte abaixo de 11 pt ou esconder colunas para caber.

**Impressão:** as regras de rolagem não se aplicam ao PDF/impressão — no `@media print`, as tabelas quebram em páginas (`break-inside: avoid` por linha; repetir cabeçalho por página via `thead { display: table-header-group }`), mantendo o mínimo de 11 pt.

### 6.7 Impressão do Resumo Executivo — REGRAS OBRIGATÓRIAS (v1.2)

O Resumo Executivo é exportado em **PDF formato A4 retrato** (210 × 297 mm), pronto para impressão e assinatura física. Regras inegociáveis:

**Página e margens**

| Item | Regra |
|---|---|
| Formato | A4 retrato — `@page { size: A4 portrait; }` (WeasyPrint) ou `pagesize=A4` (reportlab) |
| Margens | 20 mm superior/inferior · 18 mm laterais |
| Rodapé | Conforme seção 6.3, em todas as páginas |
| Tipografia | Century Gothic, mínimo 11 pt (seção 6.5) |

**Cabeçalho do documento**

- Logomarca oficial na **variante de fundo branco** (`logo_macrogestao_fundo_branco`, seção 6.2) no canto superior esquerdo, altura **1,5 cm**, proporção ≈ 4:1 preservada, sempre sobre fundo branco — o cabeçalho do PDF **não** usa barra escura; a variante de fundo preto (v1.3) é exclusiva de telas escuras e não entra no Resumo Executivo.
- À direita da logo: nome do projeto, versão do documento e data de geração do snapshot.
- A logomarca é repetida no topo de **todas as páginas** do PDF (`@page` header ou `onPage` callback).

**Gráfico — nunca cortado entre páginas**

1. O gráfico combinado (barras de entradas/saídas + linha de fluxo acumulado) é inserido no PDF como **imagem única** (PNG exportado do Plotly/matplotlib) dentro de contêiner com `break-inside: avoid; page-break-inside: avoid;`.
2. Dimensionar para caber integralmente na área útil de uma página A4: largura máxima 174 mm (largura útil), altura máxima ≈ 110 mm.
3. Se o espaço restante da página corrente for insuficiente, o gráfico **desce inteiro para a página seguinte** (comportamento natural do `break-inside: avoid`) — é proibido reduzir a fonte dos rótulos abaixo de 11 pt para forçar encaixe.
4. A mesma regra de integridade (`break-inside: avoid`) vale para o bloco de verificação de caixa e para o bloco de assinaturas.

**Bloco de assinaturas (obrigatório, última seção do documento)**

- Duas áreas de assinatura lado a lado (duas colunas de igual largura, separação ≥ 15 mm):

| Coluna esquerda | Coluna direita |
|---|---|
| Linha de assinatura (traço contínuo, largura ≥ 70 mm) | Linha de assinatura (traço contínuo, largura ≥ 70 mm) |
| **Responsável pelo Projeto** | **Gestão da Empresa** |
| Nome: `projeto.responsavel` (pré-impresso) | Nome: campo em branco para preenchimento manual |
| Data: ____/____/______ | Data: ____/____/______ |

- Espaço vertical reservado para a assinatura manuscrita: **≥ 25 mm** acima de cada traço.
- O bloco inteiro é indivisível (`break-inside: avoid`): se não couber na página corrente, vai completo para a próxima.
- Abaixo das assinaturas, referenciar o snapshot: "Documento gerado a partir do snapshot nº {id} de {data/hora}" — garante que o que foi assinado corresponde a números congelados (tabela `aprovacao`, seção 3.5).

---

## 7. FORMATAÇÃO NUMÉRICA — pt-BR OBRIGATÓRIO

### 7.1 Regra geral

Em **todas as telas, relatórios e PDFs**: decimal com **vírgula**, milhar com **ponto**.

- Moeda: `R$ 1.234.567,89`
- Percentual: `8,50%`
- Meses (payback): `7,5 meses`

### 7.2 Implementação

```python
from babel.numbers import format_currency, format_decimal, format_percent
format_currency(valor, "BRL", locale="pt_BR")   # R$ 1.234.567,89
format_percent(fracao, "#,##0.00%", locale="pt_BR")
```

Não usar `locale.setlocale` (dependente do SO). Centralizar em `utils/formatacao.py` — nenhum template formata número por conta própria.

### 7.3 Entrada de dados

Os campos numéricos devem **aceitar vírgula como separador decimal** na digitação (parse pt-BR antes de persistir). Internamente, armazenar sempre `Decimal` com ponto (padrão SQL).

### 7.8 Valores de referência para testes unitários

Cenário de exemplo (o mesmo embarcado na ferramenta Excel): carga 8,50%, encargos 30%, 22 dias úteis, 4,33 semanas; fontes 60.000,00 a 12% a.a. + 40.000,00 a 22% a.a.; equipe: 4.500,00 + 800,00 benefícios (mês 1, até o fim) e 2.200,00 + 500,00 (mês 2, até o fim); gastos: 25.000,00 único m1; 900,00 recorrente m1 até o fim; 8.000,00 único m2; 1.500,00 recorrente m2 com término m12; 3.500,00 único m1; 6.000,00 único m1; receitas: 950,00/dia a partir do m3 e 1.800,00/semana a partir do m5.

| Indicador | Valor esperado |
|---|---|
| WACC a.a. | 16,00% |
| Custo mensal membro 1 / membro 2 | R$ 6.650,00 / R$ 3.360,00 |
| Receita mensal equivalente 1 / 2 | R$ 20.900,00 / R$ 7.794,00 |
| Fluxo acumulado mês 24 | R$ 245.867,20 |
| Necessidade máxima de caixa | R$ 62.460,00 (mês 2) |
| Payback simples | ≈ 7,54 meses |
| Payback descontado | ≈ 7,80 meses |
| ROI 12m / 24m | ≈ 33,09% / 77,44% |
| VPL (WACC) | ≈ R$ 197.773,64 |
| TIR mensal | ≈ 16,89% |
| EVA anual aproximado | ≈ R$ 106.933,60 |

Tolerância dos testes: ±R$ 0,05 em valores monetários; ±0,01 p.p. em percentuais.

---

## 8. DIRETRIZES DE EXTENSIBILIDADE (mudanças futuras previstas)

1. **Horizonte variável**: todo loop de cálculo itera `1..parametro_projeto.horizonte_meses`. Mudar de 24 para 36 meses não pode exigir alteração de código.
2. **Novos regimes tributários**: inserir linha na tabela de domínio `regime_tributario` — telas e relatórios leem dinamicamente. Categorias de gasto não precisam de cadastro: são texto livre (v1.2); relatórios consolidados agrupam por `SELECT categoria, SUM(valor) ... GROUP BY` com normalização case-insensitive.
3. **Múltiplas fontes de recurso**: o modelo já é 1:N; a tela deve permitir N linhas (não limitar a 2).
4. **Multiempresa**: `empresa_config` já isolada; basta adicionar seletor de empresa.
5. **Sazonalidade de receita** (evolução futura): criar tabela `receita_mensal_ajuste (receita_id, mes, fator)` — o cálculo de `receita_bruta(m)` deve ficar isolado em uma única função para que esse ajuste seja plugável.
6. **Versionamento de análise**: snapshots já previstos; a comparação entre snapshots (v1 × v2 do mesmo projeto) é evolução natural.
7. Nunca apagar registros de domínio ou históricos: usar `ativo = FALSE`.

---

## 9. ESTRUTURA DE PASTAS SUGERIDA

```
padronizacao_projetos/
├── alembic/                  # migrações
├── app/
│   ├── models/               # SQLAlchemy (1 arquivo por agregado)
│   ├── services/
│   │   ├── calculo_financeiro.py
│   │   └── snapshots.py
│   ├── utils/
│   │   └── formatacao.py     # pt-BR centralizado
│   ├── web/                  # rotas + templates Jinja2
│   │   ├── templates/
│   │   └── static/theme.css  # paleta cinza/preto/amarelo
│   └── reports/              # geração de PDF (resumo executivo)
├── tests/
│   └── test_calculo_financeiro.py   # cenário da seção 7.8
└── seeds.py                  # dados de domínio iniciais
```

---

*Especificação elaborada a partir da ferramenta Excel "Ferramenta_Padronizacao_Novos_Projetos.xlsx" (v1.0). Em caso de divergência entre esta especificação e a planilha, os valores de referência da seção 7.8 prevalecem como fonte de verdade dos cálculos.*
