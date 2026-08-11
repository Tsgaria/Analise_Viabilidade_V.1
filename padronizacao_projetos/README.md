# Sistema de Padronização de Novos Projetos — Macrogestão

Implementação em Python da especificação técnica v1.3 (`Especificacao_Tecnica_Padronizacao_Projetos_v1_3.md`):
cadastro, avaliação financeira (WACC, payback, ROI, VPL, TIR, EVA aproximado) e aprovação de novos
projetos, com Resumo Executivo imprimível em PDF A4.

## Stack efetivamente usada (e onde diverge da recomendação da especificação)

| Camada | Tecnologia | Observação |
|---|---|---|
| Linguagem | Python 3.13 | — |
| ORM / Migrações | SQLAlchemy 2.x / Alembic | Conforme especificação |
| Banco | SQLite por padrão (`DATABASE_URL` para PostgreSQL) | Conforme especificação |
| Interface | Flask + Jinja2 | Conforme especificação |
| Gráfico em tela | Plotly.js (bundle local, sem CDN) | Conforme especificação |
| Gráfico no PDF | **matplotlib**, não Plotly+kaleido | kaleido embute um Chromium headless que **trava indefinidamente** neste ambiente Windows (subprocesso nunca retorna — confirmado em teste). matplotlib gera o mesmo PNG combinado (barras + linha) sem subprocesso/browser. |
| PDF | **reportlab**, não WeasyPrint | WeasyPrint depende de bibliotecas nativas GTK/Pango/cairo que não estão instaladas no Windows e exigiriam instalação a nível de sistema. A própria especificação lista `WeasyPrint ou reportlab` como alternativas equivalentes (seção 2). |
| Formatação pt-BR | `babel` | Conforme especificação |
| TIR | `numpy_financial.irr` | Conforme especificação |

## Tipografia — Century Gothic

A especificação exige Century Gothic (fonte proprietária Monotype/Office) embarcada, com fallback livre
caso não licenciada (seção 6.5). Não há licença da Century Gothic original disponível neste projeto.

Foi usada a família **SansSerifFLF** (licença livre para uso comercial) como substituto visual, registrada
como `CenturyGothicSub` em `app/web/static/fonts/`:

- `.otf` — usados no `@font-face` da web (navegadores renderizam OTF/CFF nativamente)
- `.ttf` — os mesmos 4 pesos convertidos com `otf2ttf` (contornos CFF → TrueType), porque o reportlab
  **não** aceita fontes OpenType com contornos PostScript/CFF. Usados no PDF.

A pilha CSS (`theme.css`) tenta `"Century Gothic"` primeiro — em máquinas com Office/Windows instalado, o
substituto nunca é usado, a fonte original aparece nativamente (conforme previsto na seção 6.5.1 da
especificação). Para usar a fonte original licenciada no PDF, basta substituir os 4 arquivos `.ttf` em
`app/web/static/fonts/CenturyGothicSub-{Regular,Bold,Italic,BoldItalic}.ttf` pelos `GOTHIC.TTF`,
`GOTHICB.TTF`, `GOTHICI.TTF` (e uma variante bold-italic) licenciados — nenhum código muda.

## Configuração inicial

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python seeds.py
.venv\Scripts\python wsgi.py
```

Acesse `http://127.0.0.1:5000`.

## Testes

```powershell
.venv\Scripts\python -m pytest tests/ -v
```

`tests/test_calculo_financeiro.py` valida a camada de cálculo contra o cenário de referência da seção 7.8
da especificação (WACC, custos de equipe, receitas equivalentes, fluxo acumulado, payback, ROI, VPL, TIR,
EVA) — esses valores são a fonte de verdade dos cálculos.

## Estrutura

```
padronizacao_projetos/
├── alembic/                     # migrações versionadas
├── app/
│   ├── config.py                # config agnóstica SQLite/PostgreSQL
│   ├── db.py                    # engine/sessão SQLAlchemy
│   ├── models/                  # 1 arquivo por agregado (seção 3)
│   ├── services/
│   │   ├── calculo_financeiro.py  # WACC, fluxo mensal, indicadores, EVA (seção 4) — funções puras
│   │   ├── snapshots.py           # congelamento de indicadores (seção 3.5)
│   │   └── grafico.py             # dados p/ Plotly.js (tela) e PNG matplotlib (PDF)
│   ├── utils/
│   │   ├── formatacao.py        # pt-BR centralizado (seção 7)
│   │   └── validacoes.py        # validações de entrada (seção 5)
│   ├── web/                     # rotas Flask + templates Jinja2 + theme.css
│   └── reports/
│       └── resumo_executivo.py  # PDF A4 via reportlab (seção 6.7)
├── tests/
│   └── test_calculo_financeiro.py
├── seeds.py                     # regimes tributários + empresa_config
└── wsgi.py                      # ponto de entrada (`python wsgi.py`)
```

## Extensibilidade (seção 8)

- Horizonte: todo cálculo lê `parametro_projeto.horizonte_meses` — nunca assume 24 fixo.
- Novos regimes tributários: inserir linha em `regime_tributario` (nunca hardcoded).
- Categoria de gasto: texto livre (autocomplete via `SELECT DISTINCT categoria` por projeto).
- Abas: geradas dinamicamente a partir de `app/web/abas.py` — incluir/reordenar não exige tocar em layout.
- Multiempresa: `empresa_config` já isolada; hoje o app assume um único registro (`session.query(EmpresaConfig).first()`).

## Pendências conhecidas

- Fonte Century Gothic original — ver seção acima (substituto livre em uso).
- Sem autenticação/controle de acesso (fora do escopo da especificação v1.3).
- `DATABASE_URL` para PostgreSQL não foi testado neste ambiente (só SQLite) — código é agnóstico, mas vale validar antes de produção multiusuário.
