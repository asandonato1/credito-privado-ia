# Triagem — VIBRA

Documentos em `reports\VIBRA`. Texto paginado em `reports\VIBRA_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `VIBRA_ITR-1T26.pdf` | 120 | 120 |
| `VIBRA_Release-1T26.pdf` | 23 | 23 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`VIBRA_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 29, 30, 43, 77, 82, 83, 104 |
| `ebitda` | 25, 26, 27, 28, 29, 30, 31, 32, 33, 35, 39, 43 … (+3) |
| `net_income` | 7, 10, 11, 17, 20, 21, 25, 35, 66, 77 |
| `net_debt` | 59 |
| `gross_debt` | 4, 14, 41, 57, 80, 96, 97, 107, 110 |
| `cash` | 3, 9, 13, 19, 35, 40, 46, 96, 99, 107, 110 |
| `short_term_debt` | 4, 14, 26, 27, 31, 41, 67, 68, 101, 106, 108, 112 … (+1) |
| `net_financial_expense` | 6, 16, 43, 80, 82, 83, 100 |
| `equity` | 1, 4, 10, 11, 14, 20, 21, 41, 50, 67, 68, 76 … (+3) |
| `capex` | 3, 8, 13, 18, 19, 31, 34, 35, 38, 40, 43, 46 … (+10) |
| `net_debt_to_ebitda` | 25, 26, 27, 33, 59 |
| *ausentes* | `interest_expense`, `debt_to_capital` |

**`VIBRA_Release-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 6, 7, 8, 9, 17, 20, 21 |
| `ebitda` | 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 17, 21 |
| `net_income` | 3, 6, 9, 10, 13, 17, 20 |
| `net_debt` | 11 |
| `gross_debt` | 11, 19 |
| `cash` | 11, 13, 18 |
| `short_term_debt` | 4, 9, 19 |
| `net_financial_expense` | 6, 10, 20, 21 |
| `equity` | 19 |
| `capex` | 9, 12, 13, 16, 18, 20, 21 |
| `net_debt_to_ebitda` | 3, 4, 5, 11 |
| *ausentes* | `interest_expense`, `debt_to_capital` |

## Estrutura da dívida


**`VIBRA_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 59, 60 |
| debentures | 13, 33, 40, 57, 58, 59, 60, 96, 97, 110, 112, 116 |
| cronograma | 59, 101, 107 |
| garantias | 60, 94, 108, 109 |
| 12.431 | 33, 83 |
| swaps | 3, 4, 7, 9, 10, 13, 14, 17, 19, 22, 33, 35 … (+19) |
| partes_relacionadas | 47, 111 |

**`VIBRA_Release-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| debentures | 11, 18 |
| 12.431 | 11 |
| swaps | 11, 13, 18, 19 |

## Avisos

- `VIBRA_ITR-1T26.pdf`: 1 página(s) sem texto (120). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `VIBRA_Release-1T26.pdf`: 1 página(s) sem texto (23). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
