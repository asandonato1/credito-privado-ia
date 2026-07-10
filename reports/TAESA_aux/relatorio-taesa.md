# Transmissora Alianca de Energia Eletrica S.A. — Análise de Crédito (1T26)

> Fontes: Earnings Release 1T26 (TAESA, 06/05/2026)  
> Data-base: 2026-03-31  ·  CNPJ: **não confirmado**  
> Também conhecida como: TAESA, Companhia  
> Tickers: TAEE3, TAEE4, TAEE11

*Índices calculados por `credit/metrics.py` a partir de fatos verificados contra o documento. O modelo não computa quocientes.*

## 1. Recomendação

| Campo | Veredito |
|---|---|
| **Decisão** | **CONDICIONAL** |
| **Rating implícito** | AAA(bra) (brazilian national), viés at-ceiling |
| Confiança | medium |

**Condições:**

- Obter a escritura da emissao especifica e confirmar garantia, covenants, cross-default e vencimento antecipado
- Confirmar o enquadramento na Lei 12.431 (incentivada): se PF, o retorno liquido isento muda o spread exigido; se PJ tributado, a comparacao e outra
- Confirmar indexador, taxa e cronograma de amortizacao da emissao alvo
- Observar o spread no secundario (ANBIMA): so entao 'spread que exijo' vira 'spread que compensa'
- Monitorar a alavancagem proporcional: acima de ~4,5x sustentada com payout de 100%, passar a Passar

## 2. Tese

TAESA e um monopolio natural regulado de transmissao: RAP contratada, indexada a IPCA/IGP-M e concessoes longas (majoritariamente 2031/2032, algumas ate 2042), margem EBITDA de 85,8% e receita altamente previsivel. A qualidade do ativo sustenta rating AAA(bra). O ponto de atencao nao e o ativo, e a alavancagem e a estrutura: a DL/EBITDA proporcional reportada e de 4,2x (4,1x no 4T25), no topo do intervalo confortavel para transmissao, e sobe num ciclo de CapEx enquanto a Companhia distribui 100% do lucro regulatorio (payout 100% em 2025 e no 1T26), removendo a alavanca de desalavancagem por retencao. A divida de longo prazo, o acesso comprovado ao mercado (21a emissao de R$ 800 mm) e os swaps CDI<->IPCA da 17a/18a (efeito MTM liquido nulo por hedge accounting, que altera a exposicao real por indexador) mitigam liquidez, mas nao a trajetoria de leverage. Como credor, o upside e limitado a receber de volta: a decisao e condicional a ver a escritura, o enquadramento 12.431 e o spread de secundario.

## 3. Índices

| Métrica | Valor | Conta |
|---|---|---|
| DL/EBITDA [regulatory] | — | *fato ausente: ebitda@LTM_1T26[regulatory] (ha ESTIMATIVA para ['ebitda'], nao usada)* |
| DL/(DL+PL) | — | *net_debt ou equity ausente* |
| EBITDA/desp.fin.liquida | 1.821 | `562.1 / 308.7` |
| EBITDA/juros (ex-var.monetaria) | — | *fato ausente: interest_expense@1T26[regulatory] (ha ESTIMATIVA para ['ebitda'], nao usada)* |
| caixa/divida curto prazo | — | *fato ausente: short_term_debt@1T26[regulatory]* |
| divida CP / divida bruta | — | *fato ausente: short_term_debt@1T26[regulatory]* |

**Estimativas registradas, não usadas em nenhum cálculo:**

- `ebitda@LTM_1T26` entre 2,100.0 e 2,280.0 (regulatory). Anualizacao do EBITDA regulatorio trimestral de R$ 562,1 mm (1T26): 4 x 562,1 = 2.248; ajuste para baixo pelos trimestres anteriores dado o crescimento de +10,3% a/a, faixa 2.100-2.280. *Não reportado porque: O release divulga apenas o EBITDA regulatorio trimestral; nao publica EBITDA 12 meses (UDM). O 4,2x reportado usa EBITDA proporcional 12m, base distinta..*

## 3b. Reconciliação — o índice do emissor contra a nossa conta

| Índice | Emissor | Nosso | Δ | Veredito |
|---|---|---|---|---|
| `net_debt_to_ebitda`@1T26 (p.20) | 4.200 | — | — | **BASE DIFERENTE** |

- `net_debt_to_ebitda`: emissor usa [regulatory_jv], calculamos em [regulatory]. EBITDA proporcional 12 meses (consolidacao proporcional das participacoes); o release nao publica esse EBITDA, apenas o regulatorio trimestral

*Concordância dentro do arredondamento prova que os componentes extraídos são os mesmos que o emissor usou — valida a extração inteira. Divergência além disso é onde se pega uma companhia redefinindo EBITDA.*

## 4. Instrumentos

| Código | Emissão | Montante | Indexador | Taxa | vs. benchmark | 12.431 | Garantia |
|---|---|---|---|---|---|---|---|
| — | 7ª | — | — | — | — | **não estabelecido** | unknown |
| — | 11ª | — | — | — | — | **não estabelecido** | unknown |
| — | 14ª | — | — | — | — | **não estabelecido** | unknown |
| — | 15ª | — | — | — | — | **não estabelecido** | unknown |
| — | 16ª | — | — | — | — | **não estabelecido** | unknown |
| — | 17ª | — | — | — | — | **não estabelecido** | unknown |
| — | 18ª | — | — | — | — | **não estabelecido** | unknown |
| — | 21ª | R$ 800 mm | — | — | — | **não estabelecido** | unknown |
| Janauba-1a | 1ª | — | — | — | — | **não estabelecido** | unknown |

## 5. Covenants — limiar contratual contra a nossa conta

| Covenant | Credor | Observado | Limite | Veredito | Declarado |
|---|---|---|---|---|---|

## 6. Riscos

**1. Alavancagem proporcional elevada (4,2x) e crescente, com payout de 100% do lucro** — severidade high, probabilidade medium. Gatilhos: T1, T7.
   - *Mitigante:* RAP regulada, contratada e indexada a IPCA/IGP-M, com margem EBITDA de 85,8%
   - *Mitigante:* Concessoes longas (vencimentos majoritarios em 2031/2032, algumas ate 2042)
   - *Mitigante:* Acesso comprovado ao mercado de divida (21a emissao de R$ 800 mm no trimestre)
   - *Mitigante:* Dividendos das controladas em conjunto (TBE, AIE, ETAU) reforcam o servico da divida holding

**2. Opacidade da estrutura de divida: sem covenant, garantia, cross-default ou enquadramento 12.431 divulgados** — severidade medium, probabilidade medium. Gatilhos: T3.
   - *Mitigante:* Emissor de porte com historico de acesso recorrente ao mercado de debentures
   - *Mitigante:* Setor regulado com fluxo de caixa previsivel reduz probabilidade de gatilho de covenant

**3. Compressao de cobertura por juros altos (CDI)** — severidade medium, probabilidade medium-high. Gatilhos: T2, T5.
   - *Mitigante:* Parte relevante da divida indexada a IPCA, hedge natural com a RAP tambem indexada a IPCA
   - *Mitigante:* Swaps da 17a/18a emissoes reduziram o spread das dividas em CDI
   - *Mitigante:* Despesa financeira liquida caiu 10,3% a/a apesar do CDI mais alto

**4. Execucao dos greenfields e RAP ainda nao plena** — severidade medium, probabilidade medium-low. Gatilhos: T6.
   - *Mitigante:* Pitiguari entrou em operacao total com 21 meses de antecipacao
   - *Mitigante:* Entradas parciais de Tangara e Saira ja gerando RAP
   - *Mitigante:* Investimento ANEEL greenfield relativamente modesto (R$ 4,3 bi) para o porte da Companhia

## 7. Prêmio exigido

- **CDI, 7 anos:** +90 a +120 bps (AAA transmissao; sem covenant de manutencao divulgado exige premio no topo da faixa)
- **IPCA, 12 anos:** -20 a +30 bps (vs NTN-B de prazo equivalente; se incentivada 12.431, spread ainda mais comprimido para PF)

*Isto é o spread que se exigiria para o risco medido. Não é uma afirmação de que o spread praticado compensa — sem preço de secundário, essa segunda pergunta não tem resposta.*

## 8. Monitores

| ID | Tipo | Condição | Severidade | Ação |
|---|---|---|---|---|
| T1 | metric | `net_debt_to_ebitda > 4.5` [regulatory_jv] | high | Rever vies do rating para negativo; elevar spread exigido; reavaliar decisao |
| T2 | metric | `interest_coverage < 1.6` [regulatory] | medium | Alerta de compressao de cobertura por CDI alto; investigar custo de rolagem e mix CDI/IPCA |
| T3 | event | Divulgacao de covenant financeiro, cross-default, vencimento antecipado ou quebra em qualquer emissao da TAESA (release nao divulga nenhum) | high | Confrontar limiar contra alavancagem de 4,2x; se covenant proximo, reprecificar |
| T4 | event | Acao de rating sobre a TAESA (nao consta rating no release) | high | Reprecificar spread exigido conforme mudanca de escala/perspectiva |
| T5 | event | Alteracao, liquidacao ou MTM material dos swaps CDI<->IPCA da 17a e 18a emissoes; mudanca na exposicao real por indexador | medium | Reavaliar exposicao economica a CDI vs IPCA e risco de base do hedge |
| T6 | event | Atraso ou estouro de CapEx nos greenfields (Saira, Tangara, Janauba, Jurua) ou reforcos ainda nao energizados | medium | RAP contratada demora a entrar; alavancagem permanece elevada; rever T1 |
| T7 | event | Manutencao de payout de 100% do lucro regulatorio ou distribuicao extraordinaria durante o ciclo de CapEx | medium | Confirmar que a alavancagem sobe por falta de retencao de lucro; agravar T1 |

## 9. Lacunas bloqueantes

- **Escrituras das emissoes (7a, 11a, 14a, 15a, 16a, 17a, 18a, 21a e 1a de Janauba)** — Definem garantia (quirografaria/real/fidejussoria), covenants financeiros, cross-default, vencimento antecipado, resgate e repactuacao. Sem elas nao ha analise instrumento a instrumento.
- **Enquadramento na Lei 12.431 (incentivada) de cada emissao** — O release nao contem 'incentivada' nem '12.431'. A isencao de IR para PF muda o retorno liquido e o spread exigido; sem confirmar, incentivada_12431 fica null e a comparacao de carrego liquido e impossivel.
- **Preco/spread das debentures no mercado secundario (ANBIMA)** — Converte 'spread que eu exigiria' em 'o spread ofertado compensa'. Sao perguntas distintas; sem o secundario a segunda e inrespondivel.

## 10. Argumento contra a própria conclusão

O caso oposto -- investir sem ressalva -- e forte: AAA regulado, margem de 85,8%, RAP contratada e indexada a inflacao, concessoes longas, geracao de caixa robusta e acesso recorrente ao mercado, com liquidez confortavel e sem parede de vencimentos aparente. Perde porque sou credor, nao socio: nao sou pago por (i) alavancagem de 4,2x e crescente com payout de 100% do lucro, sem retencao que sirva de colchao; (ii) uma estrutura de divida que nao consigo enxergar -- o release nao divulga um unico covenant financeiro, garantia, cross-default nem enquadramento 12.431; e (iii) o risco de indexador embutido nos swaps 17a/18a. Sem covenant de manutencao, a protecao do credor depende inteiramente do fluxo regulado; isso e suficiente ate um estouro de CapEx ou choque de juros, quando nao ha qualquer trip-wire contratual. O premio ofertado precisa pagar essa opacidade, e sem o secundario nao da para afirmar que paga.
