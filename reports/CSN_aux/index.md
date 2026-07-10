# Triagem — CSN

Documentos em `reports\CSN`. Texto paginado em `reports\CSN_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `CSN-Apresentacao-1T26.pdf` | 25 | 9, 13, 17, 20, 22, 25 |
| `CSN_1T26-Desempenho-ESG-1.pdf` | 15 | 14, 15 |
| `CSN_1T26_PT-1.pdf` | 24 | 24 |
| `CSN_ITR-1T26.pdf` | 117 | 117 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`CSN-Apresentacao-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 12, 15, 21 |
| `ebitda` | 2, 3, 6, 7, 12, 15, 16, 19, 21 |
| `net_debt` | 7 |
| `cash` | 7, 8 |
| `net_financial_expense` | 6 |
| `capex` | 4, 6 |
| `net_debt_to_ebitda` | 2, 7 |
| *ausentes* | `net_income`, `gross_debt`, `short_term_debt`, `interest_expense`, `equity`, `debt_to_capital` |

**`CSN_1T26-Desempenho-ESG-1.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| *ausentes* | `revenue`, `ebitda`, `net_income`, `net_debt`, `gross_debt`, `cash`, `short_term_debt`, `net_financial_expense`, `interest_expense`, `equity`, `capex`, `net_debt_to_ebitda`, `debt_to_capital` |

**`CSN_1T26_PT-1.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 3, 6, 10, 13, 16, 17, 18 |
| `ebitda` | 2, 3, 5, 6, 7, 10, 14, 16, 17, 18 |
| `net_income` | 4 |
| `net_debt` | 2, 3, 6, 7 |
| `gross_debt` | 6, 7 |
| `cash` | 3, 7 |
| `short_term_debt` | 7, 9 |
| `net_financial_expense` | 3, 4, 6 |
| `equity` | 8 |
| `capex` | 3, 5, 8 |
| `net_debt_to_ebitda` | 2, 3, 6, 7 |
| *ausentes* | `interest_expense`, `debt_to_capital` |

**`CSN_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 23, 26, 30, 33, 36, 37, 38, 62, 95, 98 |
| `ebitda` | 22, 23, 25, 26, 27, 30, 34, 36, 37, 38, 70, 109 … (+4) |
| `net_income` | 6, 7, 9, 10, 15, 18, 19, 24, 62, 97 |
| `net_debt` | 22, 23, 26, 27, 70, 110, 111 |
| `gross_debt` | 4, 7, 13, 16, 26, 27, 48, 49, 51, 62, 70, 71 … (+7) |
| `cash` | 3, 8, 12, 17, 23, 27, 48, 51, 53, 57, 62, 70 … (+7) |
| `short_term_debt` | 4, 13, 27, 29, 48, 51, 56, 62, 68, 70, 87, 94 … (+2) |
| `net_financial_expense` | 5, 14, 23, 24, 26, 54, 62, 77, 80, 82, 94, 95 … (+1) |
| `equity` | 1, 4, 9, 10, 13, 18, 19, 28, 52, 72, 77, 78 … (+6) |
| `capex` | 3, 4, 6, 7, 9, 12, 15, 16, 18, 23, 25, 28 … (+14) |
| `net_debt_to_ebitda` | 22, 23, 26, 27, 109, 110, 111, 112, 113 |
| *ausentes* | `interest_expense`, `debt_to_capital` |

## Estrutura da dívida


**`CSN-Apresentacao-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| debentures | 8 |
| swaps | 6 |

**`CSN_1T26_PT-1.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| cronograma | 6, 7, 8 |
| garantias | 17 |
| swaps | 6, 8 |

**`CSN_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 70 |
| debentures | 49, 68, 69, 75, 80, 81, 82 |
| cronograma | 26, 27, 28, 49, 53, 69, 80, 81 |
| garantias | 37, 53, 93, 96, 101 |
| 12.431 | 92 |
| swaps | 3, 4, 7, 9, 10, 12, 13, 16, 18, 19, 26, 28 … (+20) |
| partes_relacionadas | 3, 7, 8, 12, 16, 45, 54, 56, 71, 72, 87, 89 … (+2) |

## Avisos

- `CSN-Apresentacao-1T26.pdf`: 6 página(s) sem texto (9, 13, 17, 20, 22, 25). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `CSN_1T26-Desempenho-ESG-1.pdf`: 2 página(s) sem texto (14, 15). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `CSN_1T26_PT-1.pdf`: 1 página(s) sem texto (24). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `CSN_ITR-1T26.pdf`: 1 página(s) sem texto (117). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
