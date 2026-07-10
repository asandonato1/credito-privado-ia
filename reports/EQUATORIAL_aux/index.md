# Triagem — EQUATORIAL

Documentos em `reports\EQUATORIAL`. Texto paginado em `reports\EQUATORIAL_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `EQUATORIAL_ITR-1T26.pdf` | 152 | 152 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`EQUATORIAL_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 52, 54 |
| `ebitda` | 23, 24, 25, 27, 31, 33, 34, 45, 46, 47, 52, 54 … (+6) |
| `net_income` | 5, 6, 8, 9, 15, 16, 19, 20, 24, 25, 27, 33 … (+13) |
| `net_debt` | 23, 24, 34, 103, 106 |
| `gross_debt` | 4, 7, 13, 18, 34, 60, 64, 68, 101, 102, 103, 112 … (+2) |
| `cash` | 3, 7, 11, 18, 60, 64, 68, 78, 98, 100, 125, 137 |
| `short_term_debt` | 4, 13, 23, 24, 35, 64, 82, 100, 105, 121, 122, 131 |
| `net_financial_expense` | 5, 15, 25, 27, 32, 45, 47, 52, 53, 54, 55, 56 … (+10) |
| `interest_expense` | 7, 17, 68, 134, 137 |
| `equity` | 1, 4, 8, 9, 14, 19, 20, 58, 60, 61, 64, 67 … (+6) |
| `capex` | 3, 11, 23, 24, 25, 27, 29, 36, 37, 47, 60, 64 … (+13) |
| `net_debt_to_ebitda` | 23, 24, 34, 103, 106, 107 |
| *ausentes* | `debt_to_capital` |

## Estrutura da dívida


**`EQUATORIAL_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 23, 24, 34, 58, 103, 106, 107, 125 |
| debentures | 4, 7, 13, 18, 34, 60, 64, 68, 86, 104, 105, 106 … (+8) |
| cronograma | 100, 102, 106 |
| garantias | 85, 86, 88, 102, 105, 123, 124 |
| swaps | 3, 7, 8, 9, 11, 13, 18, 19, 20, 52, 64, 67 … (+21) |
| partes_relacionadas | 60, 84, 85, 112, 113, 119 |

## Avisos

- `EQUATORIAL_ITR-1T26.pdf`: 1 página(s) sem texto (152). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
