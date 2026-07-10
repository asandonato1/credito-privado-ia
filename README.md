# Crédito privado local — análise e mandato assistidos por IA

Prova de conceito de como a IA generativa apoia a gestão de uma carteira de
crédito privado brasileiro (debêntures). O princípio que rege tudo:

> **O LLM propõe, o Python confere.**
>
> O modelo emite apenas fatos citados (com página) e julgamento qualitativo
> (tese, risco, veredito de crédito). Toda aritmética e todo veredito de
> aderência são determinísticos, em Python. Um número só chega ao parecer pela
> cadeia `Fact → verify → metrics → latex` — nunca digitado na prosa.

## As quatro peças

| Pasta | Papel |
|---|---|
| `credit/` | **Análise de crédito do emissor.** Do PDF ao parecer verificado: triagem, extração de fatos, verificação contra a página, cálculo de índices, projeção em LaTeX. |
| `portfolio/` | **Mandato e aderência.** Lê o mandato (JSON), confronta as posições do book com as regras e emite os vereditos (PASS / WARN / BREACH / NOT_CHECKABLE). |
| `reports/` | **Fontes e entregáveis.** `reports/<EMISSOR>/` guarda os PDFs (read-only); `reports/<EMISSOR>_aux/` recebe tudo que o pipeline produz (texto extraído, JSON verificado, parecer). |
| `tools/` | **Utilitários transversais.** Hoje, `compile_pdf.py` — compila um `.tex` em PDF. |

## Ambiente

Interpretador é o conda env **`flab`** (o base do Anaconda não tem as
dependências). Rode sempre da raiz do projeto.

```bash
PY="/c/Users/arthu/anaconda3/envs/flab/python.exe"
```

Extração de PDF usa `pdftotext -table -enc UTF-8` (Xpdf 4). Não há toolchain
LaTeX garantida na máquina: os pareceres são entregues em `.tex`; compilá-los é
um passo opcional (`tools/compile_pdf.py`).

## Fluxo 1 — Analisar o crédito de um emissor

Do PDF a um parecer verificado. Os artefatos vão para `reports/<EMISSOR>_aux/`;
a fonte em `reports/<EMISSOR>/` nunca é tocada.

```bash
# 1. Triagem: extrai o texto paginado e mapeia em que página cada fato aparece
$PY -m credit.workspace KLABIN

# 2. (o agente credit-analyst-debentures escreve o JSON conforme CreditOpinion)

# 3. Verificação: cada fato é conferido contra a página que cita. DEVE sair 0
$PY -m credit.ingest reports/KLABIN_aux/klabin_1t26.json \
      --pdf reports/KLABIN/KLABIN_Release-1T26.pdf \
      --pdf reports/KLABIN/KLABIN_ITR-1T26.pdf

# 4. Parecer: projeta o objeto verificado em LaTeX (apêndice cita cada página)
$PY -m credit.latex reports/KLABIN_aux/klabin_1t26.json \
      -o reports/KLABIN_aux/parecer-klabin-1t26.tex
```

Códigos de saída do `ingest`: `0` limpo · `1` verificação falhou · `2` schema
inválido · `3` conjunto mínimo de fatos incompleto · `4` config inválida.
**Não está pronto enquanto o `ingest` não sair 0.** Referências úteis:
`$PY -m credit.ingest --print-schema` (schema completo) e
`credit/cases/isa_energia_1t26.json` (exemplo completo).

A análise de crédito em si é feita pelo agente **`credit-analyst-debentures`**
(em `.claude/agents/`): ele lê os documentos e emite o objeto; o Python o
verifica.

## Fluxo 2 — Construir e checar um mandato

Cada portfólio é uma pasta autocontida em `portfolio/books/<nome>/`: o mandato
(`mandato.jsonc`, com cada campo comentado), o `book.py` com as posições, e o
parecer que o gerador deposita ali.

```bash
# Validar a CONSTRUÇÃO do mandato (é válido e coerente?)
$PY -m portfolio.mandate_io validate portfolio/books/transbrasil/mandato.jsonc

# Dicionário de dados / vocabulários fechados
$PY -m portfolio.mandate_io schema

# Checar ADERÊNCIA (as posições obedecem ao mandato?) — determinístico
$PY -m portfolio.report transbrasil --summary   # vereditos no terminal
$PY -m portfolio.report transbrasil             # grava o parecer na pasta do book
```

Books disponíveis: `credito`, `transbrasil`, `vol`. O veredito de aderência é
do Python (`checks.py`/`report.py`), não do agente — o agente de portfólio
produz só a camada qualitativa (tese, etiquetagem de fator).

## Compilar um parecer em PDF (opcional)

```bash
$PY -m tools.compile_pdf reports/KLABIN_aux/parecer-klabin-1t26.tex
```

Requer um binário `pdflatex` no PATH (TeX Live / MiKTeX) e o pacote `pdflatex`
no env. Sem toolchain, o `.tex` continua sendo o entregável.

## Por que o schema, e não prosa

A prosa não sobrevive a ser relida por outro agente: um `≈3,9x [estimado]`
perde o rótulo na primeira paráfrase e vira uma decisão de alocação. O schema
(`credit/schema.py`, `portfolio/schema.py`) torna esse erro *inexprimível* — não
há campo onde um quociente possa ser digitado, e entidades são chaveadas por
CNPJ, nunca por nome. É o mecanismo, não a disciplina, que mantém fato,
cálculo e julgamento separados.
