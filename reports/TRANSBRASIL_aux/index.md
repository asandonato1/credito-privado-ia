# Triagem — TRANSBRASIL

Documentos em `reports\TRANSBRASIL`. Texto paginado em `reports\TRANSBRASIL_aux\text` (marcadores `===== [p.N] =====`, N = página do PDF).

Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.

## Documentos

| Documento | Páginas | Sem texto (imagem) |
|---|---|---|
| `TransBrasil_Energia_4T25.pdf` | 3 | 3 |

## Onde cada rótulo de fato aparece

Mesmo léxico que `credit/verify.py` usa para conferir. Se um rótulo não aparece em nenhuma página, o fato não existe como texto — é `DataGap`, não estimativa disfarçada.


**`TransBrasil_Energia_4T25.pdf`**

| Rótulo | Páginas (PDF) |
|---|---|
| `revenue` | 1 |
| `ebitda` | 1 |
| `net_income` | 1 |
| `net_debt` | 1 |
| `net_debt_to_ebitda` | 1 |
| *ausentes* | `gross_debt`, `cash`, `short_term_debt`, `net_financial_expense`, `interest_expense`, `equity`, `capex`, `debt_to_capital` |

## Estrutura da dívida


## Avisos

- `TransBrasil_Energia_4T25.pdf`: 1 página(s) sem texto (3). Todo número que só existe aí é `DataGap` — o verificador não o encontrará.
- Página impressa ≠ página do PDF. O verificador calibra o offset pela mediana dos acertos; cite a página **impressa no documento**, de forma consistente.
- Escalas diferem entre fontes: o ITR publica em **milhares**, o release em **milhões**. Declare `scale` em cada `Fact`; `metrics.py` normaliza, mas só se você disser a verdade.
