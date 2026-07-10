# Triagem — AEGEA

Documentos em `reports\AEGEA`. Texto paginado em `reports\AEGEA_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `AEGEA_ITR-1T26.pdf` | 119 | 119 |
| `AEGEA_Release-1T26.pdf` | 14 | 14 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`AEGEA_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 23, 27, 28, 29, 31, 32, 34, 35, 36, 37, 38, 39 … (+1) |
| `ebitda` | 23, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37 … (+6) |
| `net_income` | 6, 9, 10, 16, 19, 20, 36, 37, 38, 39, 40, 44 … (+4) |
| `net_debt` | 28, 29, 30, 31, 33, 35, 36, 37, 38, 39, 40, 86 |
| `gross_debt` | 4, 13, 28, 30, 31, 33, 35, 36, 37, 38, 39, 40 … (+1) |
| `cash` | 3, 8, 12, 18, 27, 28, 30, 31, 33, 35, 36, 37 … (+10) |
| `short_term_debt` | 4, 13, 23, 30, 33, 62, 64 |
| `net_financial_expense` | 5, 15, 28, 31, 35, 36, 37, 38, 39, 40, 44, 45 … (+5) |
| `interest_expense` | 78 |
| `equity` | 1, 4, 9, 10, 13, 19, 20, 67, 68, 76, 92, 104 … (+2) |
| `capex` | 3, 4, 12, 23, 24, 26, 27, 28, 29, 30, 31, 32 … (+24) |
| `net_debt_to_ebitda` | 23, 26, 27, 28, 29, 30, 31, 33, 35, 36, 37, 38 … (+3) |
| *ausentes* | `debt_to_capital` |

**`AEGEA_Release-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 4 |
| `ebitda` | 1, 4, 5, 7, 12 |
| `net_income` | 5 |
| `net_debt` | 5 |
| `cash` | 3, 6, 8, 11 |
| `short_term_debt` | 2, 5 |
| `net_financial_expense` | 3, 5 |
| `capex` | 1, 2, 3, 4, 5, 6, 8, 9, 11 |
| `net_debt_to_ebitda` | 3, 5, 10, 11, 12 |
| *ausentes* | `gross_debt`, `interest_expense`, `equity`, `debt_to_capital` |

## Estrutura da dívida


**`AEGEA_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 23, 24, 26, 27, 28, 30, 31, 33, 44 |
| debentures | 3, 7, 17, 18, 23, 35, 36, 37, 38, 39, 40, 61 … (+25) |
| cronograma | 23, 30, 33, 58, 65, 83, 84, 89, 103 |
| garantias | 84, 85, 86 |
| swaps | 3, 4, 6, 7, 8, 10, 12, 13, 14, 16, 17, 18 … (+20) |
| partes_relacionadas | 3, 7, 28, 31, 32, 44, 55, 58, 60, 61, 62, 63 … (+5) |

**`AEGEA_Release-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 3, 5, 8, 12 |
| cronograma | 2 |
| garantias | 10 |
| swaps | 9 |

## Avisos

- `AEGEA_ITR-1T26.pdf`: 1 página(s) sem texto (119). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `AEGEA_Release-1T26.pdf`: 1 página(s) sem texto (14). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
