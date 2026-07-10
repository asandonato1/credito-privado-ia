# ISA Energia Brasil S.A. — Análise de Crédito (1T26)

> Fontes: Earnings Release 1T26 (ISA Energia Brasil, 04/05/2026)  
> Data-base: 2026-03-31  ·  CNPJ: **não confirmado**  
> Também conhecida como: ISA CTEEP, CTEEP, Companhia de Transmissao de Energia Eletrica Paulista, Transmissao Paulista  
> Tickers: ISAE3, ISAE4, TRPL3, TRPL4

*Índices calculados por `credit/metrics.py` a partir de fatos verificados contra o documento. O modelo não computa quocientes.*

## 1. Recomendação

| Campo | Veredito |
|---|---|
| **Decisão** | **CONDICIONAL** |
| **Rating implícito** | AAA(bra) (brazilian national), viés at-ceiling |
| Rating público | Fitch AAA(bra), perspectiva estavel (p.17) |
| Confiança | medium-high |

**Condições:**

- obter a escritura da TRPLA3 e confirmar natureza quirografaria e cross-default
- confirmar indexador, taxa e cronograma de amortizacao
- observar spread no secundario acima de ~CDI+0,95% se CDI-linked
- se IPCA+ incentivada: apenas para PF buy-and-hold; PJ tributado = Passar

## 2. Tese

Monopolio regulado de transmissao, RAP contratada e indexada ao IPCA ate 2042, margem EBITDA de ~83% e divida 97,5% de longo prazo. O ponto de atencao nao e a qualidade do ativo, e o preco e a alavancagem: 3,72x contra covenant de 3,0x, sob waiver, no pico de um ciclo de CapEx financiado com divida.

## 3. Índices

| Métrica | Valor | Conta |
|---|---|---|
| DL/EBITDA [managerial_covenant] | 3.718 | `16,815.9 / 4,523.0` |
| DL/(DL+PL) | 0.435 | `16,815.9 / (16,815.9 + 21,815.7)` |
| EBITDA/desp.fin.liquida | 2.115 | `1,021.2 / 482.9` |
| EBITDA/juros (ex-var.monetaria) | 2.675 | `1,021.2 / 381.8` |
| caixa/divida curto prazo | 3.204 | `1,309.1 / 408.6` |
| divida CP / divida bruta | 0.025 | `408.6 / 16,297.0` |

**Estimativas registradas, não usadas em nenhum cálculo:**

- `ebitda@LTM_1T26` entre 3,900.0 e 4,000.0 (regulatory). 1T26 = 1.021,2; serie trimestral de 2025 na casa de 920-1.000; anualizacao conservadora com a trajetoria de +10,6% a/a. *Não reportado porque: release publica apenas EBITDA trimestral e o 12m gerencial.*

## 3b. Reconciliação — o índice do emissor contra a nossa conta

| Índice | Emissor | Nosso | Δ | Veredito |
|---|---|---|---|---|
| `net_debt_to_ebitda`@1T26 (p.42) | 3.720 | 3.718 | -0.002 | **CONFERE** |

- `net_debt_to_ebitda`: dentro do arredondamento

*Concordância dentro do arredondamento prova que os componentes extraídos são os mesmos que o emissor usou — valida a extração inteira. Divergência além disso é onde se pega uma companhia redefinindo EBITDA.*

## 4. Instrumentos

| Código | Emissão | Montante | Indexador | Taxa | vs. benchmark | 12.431 | Garantia |
|---|---|---|---|---|---|---|---|
| TRPLA3 | — | — | — | — | — | **não estabelecido** | unknown |
| — | 21ª s3 | R$ 2,290 mm | CDI | +84 bps | — | **não estabelecido** | unknown |
| — | 22ª | R$ 1,000 mm | IPCA | +646 bps | -87 bps vs NTN-B 2040 | sim | unknown |

## 4b. Equivalência tributária das incentivadas (PF)

O IR incide sobre o retorno **nominal**, que inclui a correção do IPCA — não sobre a taxa real. O *gross-up* ingênuo (`real / (1 − IR)`) subestima a isenta, e o erro cresce com a inflação.

**22ª emissão** — IPCA+6.46%, -87 bps vs NTN-B 2040 (⇒ benchmark a 7.33% real bruto)

| Inflação | Benchmark líq. (PF, 15%) | Ganho da isenta | Conta ingênua diria | Benchmark p/ empatar |
|---|---|---|---|---|
| 3.0% | 5.79% | **+67 bps** | +23 bps | 8.11% |
| 4.5% | 5.58% | **+88 bps** | +23 bps | 8.36% |
| 6.0% | 5.38% | **+108 bps** | +23 bps | 8.60% |

*Spread negativo contra o soberano é normal numa isenta para pessoa física. Para PJ a alíquota reduzida de 15% estreita muito a vantagem — confirmar com assessoria tributária.*

## 5. Covenants — limiar contratual contra a nossa conta

| Covenant | Credor | Observado | Limite | Veredito | Declarado |
|---|---|---|---|---|---|
| bndes_leverage | BNDES | 3.718 | <= 3.00 | **DESCUMPRIDO** | waived |
| bndes_capital | BNDES | 0.435 | <= 0.60 | cumpre | compliant |

**Headroom.** bndes_leverage: DESCUMPRIDO. Para voltar a 3.0x seria preciso EBITDA de R$ 5,605 mm vs. 4,523 mm atuais (+24%), ou reduzir divida equivalente.

## 6. Riscos

**1. Regulatorio -- RBSE** — severidade high, probabilidade medium-low. Gatilhos: T3.
   - *Mitigante:* discussao administrativa encerrada em jun/2025
   - *Mitigante:* RBSE se extingue em 2028
   - *Mitigante:* receita ex-RBSE cresceu +23,7% a/a (p.9)

**2. Alavancagem no teto + execucao do CapEx** — severidade medium, probabilidade medium. Gatilhos: T1, T2, T5.
   - *Mitigante:* RAP contratada de R$ 913,1 mm a entrar com as energizacoes
   - *Mitigante:* covenant restrito a 4,1% da divida
   - *Mitigante:* waivers historicamente concedidos a transmissoras AAA

**3. Compressao de cobertura por juros altos** — severidade medium, probabilidade medium-high. Gatilhos: T4.
   - *Mitigante:* 66% da divida em IPCA, hedge natural com a RAP
   - *Mitigante:* liability management cortou spread em ~80 bps

## 7. Prêmio exigido

- **CDI, 9 anos:** +90 a +110 bps
- **IPCA, 15 anos:** -70 a -50 bps (vs NTN-B 2040)

*Isto é o spread que se exigiria para o risco medido. Não é uma afirmação de que o spread praticado compensa — sem preço de secundário, essa segunda pergunta não tem resposta.*

## 8. Monitores

| ID | Tipo | Condição | Severidade | Ação |
|---|---|---|---|---|
| T1 | metric | `net_debt_to_ebitda > 4.0` [managerial_covenant] | medium | rever para vies AA+; Passar |
| T2 | event | nao-renovacao do waiver do BNDES para o exercicio 2026 | medium | reavaliar; quebra deixa de ser tecnica |
| T3 | event | decisao adversa do TCU sobre metodologia da RBSE (ref. TC 012.715/2017-4) | high | reavaliacao de rating |
| T4 | metric | `cash_interest_coverage < 2.3` [regulatory] | medium | alerta de compressao; investigar custo de rolagem |
| T5 | event | atraso >6m na energizacao de Serra Dourada, Itatiaia ou Piraque B3 | medium | alavancagem no teto por mais tempo; rever T1 |
| T6 | event | mudanca de perspectiva do rating Fitch AAA(bra) | high | reprecificar spread exigido |

## 9. Lacunas bloqueantes

- **Escritura da emissao TRPLA3** — define garantia (quirografaria vs. real), cross-default com o BNDES, vencimento antecipado e repactuacao
- **Indexador e taxa de emissao da TRPLA3** — sem isso nao se compara o carrego ao spread exigido
- **Enquadramento na Lei 12.431 da TRPLA3 e da 21a emissao** — a 22a e incentivada (spread negativo vs. NTN-B revela a isencao); para as demais o release nao diz. A isencao de IR para PF muda o retorno liquido e o spread exigido
- **Preco/spread da TRPLA3 no secundario** — converte 'spread que eu exigiria' em 'o spread atual compensa'; sao perguntas diferentes

## 10. Argumento contra a própria conclusão

O caso oposto -- investir sem ressalva -- e forte: AAA regulado, liquidez de 3x o curto prazo, alavancagem normal para o setor e no pico contratado do ciclo. Perde porque voce e credor, nao socio: o upside e limitado a receber de volta, e o spread ofertado nao paga premio sobre alavancagem acima do proprio covenant bancario, debentures sem covenant de manutencao, e uma cauda regulatoria (TCU/RBSE) de severidade alta ainda que improvavel.
