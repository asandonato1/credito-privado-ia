# Triagem — KLABIN

Documentos em `reports\KLABIN`. Texto paginado em `reports\KLABIN_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `KLABIN_ITR-1T26.pdf` | 152 | 152 |
| `KLABIN_Release-1T26.pdf` | 45 | 44, 45 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`KLABIN_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 24, 25, 26, 27, 32, 33, 34, 35, 36, 37, 38, 50 … (+13) |
| `ebitda` | 25, 26, 27, 32, 41, 42, 44, 46, 47, 48, 49, 51 … (+7) |
| `net_income` | 7, 10, 11, 17, 20, 21, 44, 73, 75, 85, 88, 143 |
| `net_debt` | 25, 27, 48, 49 |
| `gross_debt` | 4, 9, 14, 50, 62, 64, 65, 74, 102, 107, 123, 129 … (+2) |
| `cash` | 3, 9, 13, 19, 26, 44, 48, 49, 52, 62, 65, 68 … (+10) |
| `short_term_debt` | 4, 14, 48, 62, 70, 80, 82, 84, 99, 101, 132 |
| `net_financial_expense` | 6, 16, 26, 41, 44, 51, 61, 68, 71, 72, 82, 83 … (+12) |
| `equity` | 1, 5, 10, 11, 15, 20, 21, 50, 51, 62, 68, 70 … (+16) |
| `capex` | 3, 13, 25, 26, 28, 41, 42, 45, 46, 47, 57, 59 … (+10) |
| `net_debt_to_ebitda` | 24, 25, 27, 28, 48, 49, 57, 107 |
| *ausentes* | `interest_expense`, `debt_to_capital` |

**`KLABIN_Release-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 2, 3, 4, 5, 10, 11, 12, 13, 14, 15, 16, 28 … (+1) |
| `ebitda` | 3, 4, 5, 10, 19, 20, 22, 24, 25, 26, 27, 29 … (+3) |
| `net_income` | 22 |
| `net_debt` | 3, 5, 26, 27 |
| `gross_debt` | 28, 40, 42, 43 |
| `cash` | 4, 22, 26, 27, 30, 40, 43 |
| `short_term_debt` | 26, 40 |
| `net_financial_expense` | 4, 19, 22, 29, 39 |
| `equity` | 28, 29, 40 |
| `capex` | 3, 4, 6, 19, 20, 23, 24, 25, 35, 37, 38, 43 |
| `net_debt_to_ebitda` | 2, 3, 5, 6, 26, 27, 35 |
| *ausentes* | `interest_expense`, `debt_to_capital` |

## Estrutura da dívida


**`KLABIN_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 107 |
| debentures | 8, 9, 18, 48, 51, 52, 53, 62, 63, 65, 68, 70 … (+17) |
| cronograma | 26, 53, 56, 59, 63, 106, 140 |
| swaps | 3, 4, 8, 9, 13, 14, 18, 19, 26, 37, 41, 44 … (+35) |
| partes_relacionadas | 3, 4, 8, 13, 18, 62, 65, 68, 69, 70, 74, 78 … (+2) |

**`KLABIN_Release-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| debentures | 26, 29, 30, 31, 40, 41, 43 |
| cronograma | 4, 31, 34, 37, 41 |
| swaps | 4, 15, 19, 22, 26, 27, 28, 29, 30, 31, 40, 41 … (+1) |
| partes_relacionadas | 40, 43 |

## Avisos

- `KLABIN_ITR-1T26.pdf`: 1 página(s) sem texto (152). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- `KLABIN_Release-1T26.pdf`: 2 página(s) sem texto (44, 45). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
