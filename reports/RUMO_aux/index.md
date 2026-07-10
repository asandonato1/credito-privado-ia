# Triagem — RUMO

Documentos em `reports\RUMO`. Texto paginado em `reports\RUMO_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `RUMO_DFs-1T26.pdf` | 93 | 93 |
| `RUMO_ITR-1T26.pdf` | 102 | 102 |
| `RUMO_Release-1T26.pdf` | 17 | 17 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`RUMO_DFs-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 4, 45 |
| `ebitda` | 5, 6, 7, 8, 9, 10, 11, 13, 14, 16, 44, 45 … (+1) |
| `net_income` | 77 |
| `net_debt` | 12, 13, 14, 56 |
| `gross_debt` | 13, 14, 37, 39, 40, 51, 54, 76, 88 |
| `cash` | 9, 14, 21, 27, 37, 39, 40, 41, 51, 52, 57, 70 |
| `short_term_debt` | 22, 47, 48, 60 |
| `net_financial_expense` | 12, 14, 16, 23, 40, 45, 51, 56, 61, 88 |
| `interest_expense` | 40 |
| `equity` | 2, 19, 22, 25, 26, 64, 85 |
| `capex` | 15, 16, 21, 33, 42, 51, 56, 66, 84 |
| `net_debt_to_ebitda` | 5, 13, 14, 56, 57 |
| *ausentes* | `debt_to_capital` |

**`RUMO_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 37, 53 |
| `ebitda` | 22, 25, 27, 28, 30, 32, 34, 36, 52, 53, 64 |
| `net_income` | 7, 9, 10, 16, 19, 20, 22, 25, 85 |
| `net_debt` | 22, 25, 33, 34, 64 |
| `gross_debt` | 4, 13, 34, 45, 47, 48, 59, 62, 84, 96 |
| `cash` | 3, 8, 12, 18, 34, 36, 45, 47, 48, 49, 59, 60 … (+2) |
| `short_term_debt` | 4, 13, 55, 56, 68 |
| `net_financial_expense` | 6, 15, 33, 34, 36, 48, 53, 59, 64, 69, 96 |
| `interest_expense` | 48 |
| `equity` | 1, 4, 9, 10, 13, 19, 20, 72, 93, 99 |
| `capex` | 3, 8, 12, 17, 22, 23, 35, 36, 41, 50, 59, 64 … (+2) |
| `net_debt_to_ebitda` | 22, 23, 25, 34, 64, 65 |
| *ausentes* | `debt_to_capital` |

**`RUMO_Release-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 16 |
| `ebitda` | 1, 4, 6, 7, 9, 11, 13, 15 |
| `net_income` | 1, 4 |
| `net_debt` | 1, 4, 12, 13 |
| `gross_debt` | 13 |
| `cash` | 13, 15 |
| `net_financial_expense` | 12, 13, 15 |
| `capex` | 1, 2, 14, 15 |
| `net_debt_to_ebitda` | 1, 2, 4, 13 |
| *ausentes* | `short_term_debt`, `interest_expense`, `equity`, `debt_to_capital` |

## Estrutura da dívida


**`RUMO_DFs-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 14, 56, 57 |
| debentures | 13, 14, 22, 27, 37, 39, 40, 43, 51, 54, 55, 56 … (+4) |
| cronograma | 55 |
| garantias | 56, 71, 80, 88 |
| 12.431 | 54 |
| swaps | 12, 13, 14, 16, 21, 22, 23, 24, 25, 26, 27, 33 … (+18) |
| partes_relacionadas | 21, 22, 27, 37, 41, 43, 46, 48, 51 |

**`RUMO_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 34, 64, 65 |
| debentures | 8, 17, 34, 45, 47, 48, 51, 59, 62, 63, 64, 65 … (+3) |
| cronograma | 63 |
| garantias | 64, 79, 88, 96 |
| 12.431 | 62 |
| swaps | 3, 4, 6, 7, 8, 9, 10, 12, 13, 15, 16, 17 … (+24) |
| partes_relacionadas | 3, 4, 8, 12, 13, 17, 45, 49, 51, 54, 56, 59 |

**`RUMO_Release-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 13 |
| debentures | 13 |
| swaps | 12, 13, 15 |

## Avisos

- `RUMO_DFs-1T26.pdf`: 1 página(s) sem texto (93). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `RUMO_ITR-1T26.pdf`: 1 página(s) sem texto (102). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `RUMO_Release-1T26.pdf`: 1 página(s) sem texto (17). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
