# Triagem — ISA

Documentos em `reports\ISA`. Texto paginado em `reports\ISA_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `ISA_ITR-1T26.pdf` | 116 | 116 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`ISA_ITR-1T26.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `ebitda` | 48, 50, 105 |
| `net_income` | 7, 8, 10, 11, 17, 18, 20, 21, 23, 38, 59, 80 … (+3) |
| `net_debt` | 44, 48, 50, 96 |
| `gross_debt` | 4, 14, 27, 28, 44, 48, 59, 93, 94, 96, 103 |
| `cash` | 3, 9, 13, 19, 27, 44, 53, 59, 81, 84, 93, 94 … (+5) |
| `short_term_debt` | 4, 14, 59, 91 |
| `net_financial_expense` | 6, 16, 27, 31, 53, 59, 88, 97, 99, 104 |
| `interest_expense` | 27, 88 |
| `equity` | 1, 4, 10, 11, 14, 20, 21, 31, 36, 38, 50, 55 … (+10) |
| `capex` | 3, 4, 8, 13, 14, 23, 31, 35, 38, 41, 46, 48 … (+13) |
| `net_debt_to_ebitda` | 50 |
| `debt_to_capital` | 50 |
| *ausentes* | `revenue` |

## Estrutura da dívida


**`ISA_ITR-1T26.pdf`**

| Tema | Páginas (PDF) |
|---|---|
| covenants | 47, 50, 96 |
| debentures | 4, 8, 9, 14, 18, 19, 27, 28, 29, 32, 44, 45 … (+12) |
| cronograma | 47, 69, 95 |
| garantias | 42 |
| 12.431 | 40, 49 |
| swaps | 3, 4, 9, 13, 14, 19, 28, 46, 81, 82, 93, 94 … (+4) |
| partes_relacionadas | 3, 13, 31, 90, 91, 92, 93, 94, 102 |

## Avisos

- `ISA_ITR-1T26.pdf`: 1 página(s) sem texto (116). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
