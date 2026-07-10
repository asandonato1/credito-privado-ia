# Triagem — LOCALIZA

Documentos em `reports\LOCALIZA`. Texto paginado em `reports\LOCALIZA_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `LOCALIZA_ITR-1T26.pdf` | 105 | 105 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`LOCALIZA_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 21, 22, 23, 24, 25, 29, 30, 31, 40, 41, 42, 43 … (+4) |
| `ebitda` | 21, 22, 30, 31, 34, 38, 40, 41, 42, 43, 48, 84 |
| `net_income` | 6, 7, 9, 10, 15, 16, 18, 19, 21, 22, 34, 43 … (+12) |
| `net_debt` | 21, 36, 37, 38, 48, 62, 63, 64, 84 |
| `gross_debt` | 4, 13, 47, 84 |
| `cash` | 3, 8, 12, 17, 35, 47, 48, 50, 53, 55, 56, 62 … (+7) |
| `short_term_debt` | 4, 13, 36, 51, 65, 77, 85, 86 |
| `net_financial_expense` | 5, 14, 34, 46, 48, 52, 57, 63, 76, 84, 94, 95 … (+1) |
| `interest_expense` | 47, 55 |
| `equity` | 1, 4, 9, 10, 13, 18, 19, 51, 54, 64, 72, 75 … (+3) |
| `capex` | 3, 12, 21, 28, 35, 47, 48, 50, 59, 69, 72, 73 … (+2) |
| `net_debt_to_ebitda` | 21, 38 |
| *ausentes* | `debt_to_capital` |

## Estrutura da dívida


**`LOCALIZA_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 84 |
| debentures | 4, 8, 13, 17, 45, 47, 64, 65, 83, 84, 98 |
| cronograma | 37, 64, 72 |
| garantias | 21, 76, 83 |
| swaps | 3, 4, 7, 12, 13, 16, 37, 45, 47, 48, 50, 51 … (+14) |
| partes_relacionadas | 62, 64, 71, 76, 77, 86 |

## Avisos

- `LOCALIZA_ITR-1T26.pdf`: 1 página(s) sem texto (105). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
