# Triagem — REDEDOR

Documentos em `reports\REDEDOR`. Texto paginado em `reports\REDEDOR_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `REDEDOR_ITR-1T26.pdf` | 93 | 93 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`REDEDOR_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 21, 22, 69 |
| `ebitda` | 21, 22, 60, 65, 66 |
| `net_income` | 6, 8, 9, 14, 17, 18, 21, 86 |
| `net_debt` | 24, 60, 76 |
| `gross_debt` | 4, 12, 23, 24, 47, 76, 78 |
| `cash` | 3, 7, 11, 15, 16, 24, 28, 74, 75, 76 |
| `short_term_debt` | 4, 12, 51, 52, 58, 70, 71, 72, 79, 80 |
| `net_financial_expense` | 5, 13, 19, 21, 23, 52, 53, 54, 55, 56, 57, 60 … (+3) |
| `interest_expense` | 47, 76 |
| `equity` | 1, 4, 8, 9, 12, 17, 18, 63, 67, 68, 76, 79 … (+3) |
| `capex` | 3, 4, 11, 20, 24, 26, 27, 29, 41, 42, 43, 47 … (+3) |
| `net_debt_to_ebitda` | 76 |
| *ausentes* | `debt_to_capital` |

## Estrutura da dívida


**`REDEDOR_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| debentures | 7, 15, 23, 24, 29, 34, 35, 36, 37, 38, 39, 40 … (+11) |
| cronograma | 28, 51, 59, 81 |
| garantias | 38, 39, 59 |
| 12.431 | 34 |
| swaps | 3, 4, 7, 11, 12, 15, 23, 24, 59, 68, 73, 74 … (+11) |
| partes_relacionadas | 3, 7, 11, 12, 15, 34, 36 |

## Avisos

- `REDEDOR_ITR-1T26.pdf`: 1 página(s) sem texto (93). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
