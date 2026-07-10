# Triagem — TAESA

Documentos em `reports\TAESA`. Texto paginado em `reports\TAESA_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `6574-Earnings-Release-1T26.pdf` | 46 | 1, 46 |
| `TAESA_ITR-1T26.pdf` | 83 | 83 |
| `TAESA_Release-1T26.pdf` | 44 | 44 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`6574-Earnings-Release-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 2, 8, 9, 10, 11 |
| `ebitda` | 2, 3, 5, 6, 11, 12, 16, 17, 24, 31, 40, 41 … (+1) |
| `net_income` | 2, 5, 6, 14, 15, 16, 39, 40, 41, 45 |
| `net_debt` | 2, 17, 42 |
| `gross_debt` | 13, 17, 37, 43 |
| `cash` | 17, 36, 39, 43, 45 |
| `short_term_debt` | 17 |
| `net_financial_expense` | 5, 6, 12, 13, 15, 16, 38, 40, 41, 44 |
| `interest_expense` | 12 |
| `equity` | 17, 37, 42, 43 |
| `capex` | 2, 6, 15, 17, 18, 19, 21, 24, 29, 31, 33, 34 … (+6) |
| `net_debt_to_ebitda` | 17, 42 |
| `debt_to_capital` | 17 |

**`TAESA_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `net_income` | 7, 10, 11, 17, 18, 20, 21, 64, 78 |
| `gross_debt` | 4, 8, 14, 18, 31, 35, 56, 65, 69, 70, 73 |
| `cash` | 3, 9, 13, 19, 30, 35, 41, 49, 50, 52, 53, 66 … (+2) |
| `short_term_debt` | 4, 14, 41, 42, 46, 56 |
| `net_financial_expense` | 6, 16, 26, 27, 32, 49, 74 |
| `interest_expense` | 36 |
| `equity` | 1, 4, 10, 11, 14, 20, 21, 31, 34, 49, 63, 64 … (+2) |
| `capex` | 3, 13, 25, 26, 30, 37, 40, 41, 42, 45, 48, 49 … (+4) |
| *ausentes* | `revenue`, `ebitda`, `net_debt`, `net_debt_to_ebitda`, `debt_to_capital` |

**`TAESA_Release-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 2, 3, 11, 28 |
| `ebitda` | 2, 3, 13, 20, 24 |
| `net_income` | 2, 3, 18, 19, 33 |
| `net_debt` | 20 |
| `gross_debt` | 20 |
| `cash` | 20, 24 |
| `short_term_debt` | 8 |
| `net_financial_expense` | 3, 5, 14, 15, 31 |
| `capex` | 2, 3, 6, 9, 20, 22, 23, 24, 28, 29, 30, 31 … (+2) |
| `net_debt_to_ebitda` | 20 |
| *ausentes* | `interest_expense`, `equity`, `debt_to_capital` |

## Estrutura da dívida


**`6574-Earnings-Release-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 17, 42 |
| debentures | 3, 17, 24, 37, 39, 43, 45 |
| cronograma | 17 |
| garantias | 21 |
| swaps | 36, 37, 39, 43, 45 |
| partes_relacionadas | 36, 43 |

**`TAESA_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 50, 56, 59 |
| debentures | 4, 8, 14, 18, 23, 27, 31, 35, 41, 42, 48, 49 … (+13) |
| cronograma | 66 |
| garantias | 50 |
| 12.431 | 75 |
| swaps | 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18 … (+20) |
| partes_relacionadas | 49, 52, 53 |

**`TAESA_Release-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| debentures | 2, 5, 15, 16, 20, 32 |
| swaps | 15 |

## Avisos

- `6574-Earnings-Release-1T26.pdf`: 2 página(s) sem texto (1, 46). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `TAESA_ITR-1T26.pdf`: 1 página(s) sem texto (83). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `TAESA_Release-1T26.pdf`: 1 página(s) sem texto (44). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
