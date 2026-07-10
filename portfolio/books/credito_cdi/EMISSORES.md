# Emissores — fundo de crédito privado CDI

Nenhum nome entra no `book.py` sem um `CreditOpinion` verificado (exit 0 no
`credit.ingest`) por trás. Esta lista é a fila de trabalho, não a carteira.

## O critério de seleção

O mandato tem um teto de **10% por emissor** e **25% por fator**. O teto por
fator é o que morde. Diversificar por nome dentro do setor elétrico é diversificar
no papel: a ISA e a TAESA são ambas transmissoras presas ao mesmo processo do TCU
sobre a RBSE, e somadas estourariam `TCU_RBSE` bem antes de estourar qualquer
limite por nome.

Por isso a lista é construída **por fator**, e o setor elétrico entra com um nome
só de transmissão.

## Aprovados para análise

| # | Emissor | Setor | Fator dominante | Indexador esperado | Estado |
|---|---|---|---|---|---|
| 1 | **ISA Energia** | transmissão | `TCU_RBSE` | IPCA+ (22ª) e ? (TRPLA3) | ✅ analisado, exit 0 |
| 2 | Rumo | logística ferroviária | `REFINANCIAMENTO` | IPCA+ incentivada | documentos pendentes |
| 3 | Klabin | papel e celulose | `FX_USD` | CDI+ / IPCA+ | documentos pendentes |
| 4 | Vibra Energia | distribuição de combustíveis | — (novo fator) | CDI+ | documentos pendentes |
| 5 | Rede D'Or | saúde | — (novo fator) | CDI+ | documentos pendentes |
| 6 | Localiza | locação de veículos | — (novo fator) | CDI+ | documentos pendentes |
| 7 | Aegea Saneamento | saneamento | — (novo fator) | IPCA+ incentivada | documentos pendentes |
| 8 | Equatorial | distribuição de energia | `ANEEL_REVISAO_TARIFARIA` | IPCA+ incentivada | documentos pendentes |

Cinco desses fatores **não existem** em `portfolio/factors.py`. O registro é
vocabulário curado: acrescentá-los é um ato de revisão, feito antes da análise e
não durante. Candidatos: `SANEAMENTO_REGULATORIO`, `SAUDE_ANS`, `VAREJO_COMBUSTIVEL`,
`FROTA_VALOR_RESIDUAL`, `GRAOS_SAFRA`.

## Recusados, e por quê

**TAESA.** AAA(bra), analisada, exit 0 — e **inelegível na prática**. Carrega
`TCU_RBSE` e `TRANSMISSAO_RAP`, os mesmos fatores da ISA. Com a ISA a 9,5% do PL,
sobra pouco espaço sob o teto de 25% por fator. Comprar TAESA seria comprar mais
ISA com outro nome.

**CSN.** Analisada, exit 0, rating implícito **A(bra) com viés negativo** —
abaixo do piso de `AA-(bra)` do mandato. `universe.min_rating` a rejeita. Vale
registrar: das duas empresas que já passaram pelo agente de crédito, uma não cabe
por rating e a outra não cabe por fator. O mandato está fazendo o seu trabalho.

## Documentos — estado

| Emissor | Release 1T26 | ITR 1T26 | Triagem |
|---|---|---|---|
| ISA Energia | ✅ `reports/taesa/6574-...` (arquivo fora do lugar) | ❌ | ✅ |
| Klabin | ✅ 45 pp, verificado | ❌ | ✅ |
| Rumo | ✅ 17 pp, verificado | ❌ | ✅ |
| Aegea | ✅ 14 pp, verificado | ❌ | ✅ |
| Vibra | ✅ 23 pp, verificado | ❌ | ✅ |
| Rede D'Or | ❌ | ❌ | — |
| Localiza | ❌ | ❌ | — |
| Equatorial | ❌ | ❌ | — |

### A armadilha do portal MZ

A busca devolve URLs de `api.mziq.com` com UUID opaco e **sem identificação do
emissor**. Os títulos casam por uma frase que toda empresa brasileira usa —
"Release de Resultados 1T26". Baixando por adjacência de resultado de busca, o
release do **Grupo Madero** foi parar sob o nome da Rede D'Or, e o da **Brasil
Terrenos Holding** sob o da Localiza.

Regra: **conferir a identidade do emissor DENTRO do PDF** (razão social, ticker
B3, e-mail de RI) antes de arquivar. Um documento na pasta errada faz o agente
de crédito analisar a empresa errada com procedência impecável — o número
existe, a página confere, o rótulo confere, e a conclusão é sobre outra
companhia.

### O que a triagem já diz

Nenhum dos quatro releases traz `interest_expense`. Rumo e Aegea também não
trazem `equity` nem `gross_debt`. **O ITR fecha essas lacunas** — foi o que
aconteceu na CSN. Sem ele, metade dos índices sai indisponível.

## URLs localizadas

- **ISA Energia** (já em `reports/`)
  - Release 1T26: `https://ri.isaenergiabrasil.com.br/pt/documentos/6574-Earnings-Release-1T26.pdf`
  - Apresentação: `https://ri.isaenergiabrasil.com.br/pt/documentos/6582-ISA-ENERGIA-Resultados-1T26-vfinal.pdf`
- **Klabin** — release 1T26 via `api.mziq.com` (portal MZ); prejuízo líquido de
  R$ 497 mm no trimestre. Bom teste para a guarda de sinal do `verify.py`.
- **Rumo** — release 1T26 via `api.mziq.com`; central: `https://ri.rumolog.com/`
- **Vibra** — `https://ri.vibraenergia.com.br/notices-and-results/results-center/`
- **Rede D'Or** — `https://ri.rededorsaoluiz.com.br/en/financial-information/results-center/`
- **Localiza** — `https://ri.localiza.com/`
- **Aegea** e **Equatorial** — a localizar.

Para cada emissor, o mínimo é o **release trimestral** e o **ITR da CVM**. O ITR é
o que fecha as lacunas: na CSN, ele trouxe balanço, DRE e as notas de covenants e
de endividamento que o release não tem. Sem ele, metade dos índices sai
indisponível — como aconteceu com a TAESA, cujo release traz as demonstrações
como imagem.

Destino: `reports/<EMISSOR>/`, com os auxiliares em `reports/<EMISSOR>_aux/`
(convenção do `credit/workspace.py`).
