# Klabin S.A. — Análise de Crédito (1T26)

> Fontes: KLABIN_Release-1T26.pdf; KLABIN_ITR-1T26.pdf  
> Data-base: 2026-03-31  ·  CNPJ: **não confirmado**  
> Também conhecida como: Klabin  
> Tickers: KLBN3, KLBN4, KLBN11

*Índices calculados por `credit/metrics.py` a partir de fatos verificados contra o documento. O modelo não computa quocientes.*

## 1. Recomendação

| Campo | Veredito |
|---|---|
| **Decisão** | **CONDICIONAL** |
| **Rating implícito** | AAA(bra) (brazilian national), viés positive |
| Rating público | Fitch AAA(bra) / BB+ global, perspectiva revisada para Positiva (mar-26); Moody's AAA.br / Ba1 global, estavel (p.35 do release) |
| Confiança | medium-high |

**Condições:**

- Obter a escritura das debentures diretas: numero de emissao, garantia (esperada quirografaria por exclusao na nota 16.5), covenants proprios, cross-default e enquadramento na Lei 12.431
- Confirmar o enquadramento incentivada (Lei 12.431) da debenture IPCA+ de longo prazo antes de comparar carrego: se incentivada, avaliar apenas para PF buy-and-hold; para PJ o beneficio de IR e reduzido
- Observar o spread indicativo ANBIMA no secundario acima do minimo exigido (ver required_spread) para o indexador correspondente
- Monitorar a manutencao da trajetoria de desalavancagem (DL/EBITDA <= 3,3x) e a nao-expansao do risco sacado

## 2. Tese

Klabin e uma produtora integrada de papel e celulose com base florestal propria, portfolio diversificado (celulose de fibra curta/longa/fluff, papel-cartao/containerboard e embalagens) e escala exportadora. O credito e solido para o padrao nacional: AAA(bra)/AAA.br pelas duas agencias, desalavancagem consistente (DL/EBITDA em R$ de 4,0x para 3,1x em quatro trimestres), liquidez de R$ 8,9 bi cobrindo ~3,8x o curto prazo, prazo medio de divida de 85 meses com 93% em longo prazo, e -- fato relevante e favoravel ao credor -- ausencia de covenants financeiros de manutencao que disparem vencimento antecipado (ITR nota 16.6). O prejuizo de R$ 497 mm no 1T26 e contabil e nao-caixa, dirigido pela variacao negativa do valor justo dos ativos biologicos (-R$ 764 mm no EBIT) e pelo resultado financeiro; o EBITDA de R$ 1,7 bi e a geracao de caixa operacional permanecem positivos. A decisao e condicional porque o credito da EMPRESA e melhor conhecido do que os TERMOS das debentures: sem as escrituras nao se confirma garantia, enquadramento na Lei 12.431 nem o spread de secundario -- e para um titulo de credito e o preco relativo ao risco, nao a qualidade do ativo, que decide.

## 3. Índices

| Métrica | Valor | Base | Conta |
|---|---|---|---|
| DL/EBITDA [ifrs_adjusted]&nbsp;† | 3.226 | `ifrs_adjusted` | `24,702.0 / 7,658.0  [R$ mm]` |
| DB/EBITDA [ifrs_adjusted] | 4.386 | `ifrs_adjusted` | `33,587.0 / 7,658.0  [R$ mm]` |
| DL/(DL+PL)&nbsp;† | 0.613 | `ifrs_adjusted` | `24,702.0 / (24,702.0 + 15,579.0)  [R$ mm]` |
| EBITDA/desp.fin.liquida | 2.928 | `ifrs_adjusted` | `1,669.0 / 570.0  [R$ mm]` |
| EBITDA/juros (ex-var.monetaria) | — | — | *fato ausente: interest_expense@1T26[ifrs_adjusted]* |
| caixa/divida curto prazo | 3.797 | `ifrs_adjusted` | `8,885.0 / 2,340.0  [R$ mm]` |
| divida CP / divida bruta | 0.070 | `ifrs_adjusted` | `2,340.0 / 33,587.0  [R$ mm]` |

† Uma das pernas foi **derivada**, não lida: dívida líquida = dívida bruta − caixa, sobre fatos verificados na mesma base. Não é a dívida líquida gerencial do emissor — ignora aplicações de longo prazo, derivativos atrelados à dívida e dívida em substância fora da linha de empréstimos (risco sacado, pré-pagamento de commodity). É um **piso**.

- `DL/EBITDA [ifrs_adjusted]`: DERIVADO: gross_debt@1T26[ifrs_adjusted] p.126 - cash@1T26[ifrs_adjusted] p.26
- `DL/(DL+PL)`: DERIVADO: gross_debt@1T26[ifrs_adjusted] p.126 - cash@1T26[ifrs_adjusted] p.26

## 3b. Reconciliação — o índice do emissor contra a nossa conta

| Índice | Emissor | Nosso | Δ | Veredito |
|---|---|---|---|---|
| `net_debt_to_ebitda`@1T26 (p.3) | 3.100 | 3.226 | +0.126 | **DIVERGE** |
| `net_debt_to_ebitda`@1T25 (p.3) | 4.000 | — | — | **SEM CONTRAPARTE** |

- `net_debt_to_ebitda`: fora da tolerancia de +/-0.05: INVESTIGAR a definicao do emissor
- `net_debt_to_ebitda`: so calculamos 1T26[ifrs_adjusted]

*Concordância dentro do arredondamento prova que os componentes extraídos são os mesmos que o emissor usou — valida a extração inteira. Divergência além disso é onde se pega uma companhia redefinindo EBITDA.*

## 4. Instrumentos

| Código | Emissão | Montante | Indexador | Taxa | vs. benchmark | 12.431 | Garantia |
|---|---|---|---|---|---|---|---|

## 5. Covenants — limiar contratual contra a nossa conta

| Covenant | Credor | Observado | Limite | Veredito | Declarado |
|---|---|---|---|---|---|

## 6. Riscos

**1. Ciclo de preco de celulose e do papel-cartao -- EBITDA medido no ponto do ciclo** — severidade high, probabilidade medium. Gatilhos: T3, T1.
   - *Mitigante:* Portfolio integrado (celulose, papeis, embalagens) amortece a volatilidade de um unico produto
   - *Mitigante:* Custo caixa competitivo e base florestal propria
   - *Mitigante:* Volume +12% a/a sustentando receita mesmo com preco/cambio adversos

**2. Cambio de dois lados -- 84% da divida em moeda estrangeira** — severidade medium, probabilidade medium. Gatilhos: T3.
   - *Mitigante:* Hedge accounting em quatro programas e swaps convertendo indexadores
   - *Mitigante:* Receita parcialmente dolarizada (exportacoes + celulose precificada em USD) como hedge natural
   - *Mitigante:* Apreciacao do real no 1T26 reduziu a divida bruta em ~R$ 1,6 bi (efeito favoravel no balanco)

**3. Capex de expansao e FCF negativo prolongando a alavancagem** — severidade medium, probabilidade medium. Gatilhos: T6, T1.
   - *Mitigante:* Trajetoria de desalavancagem consistente (4,0x -> 3,1x em R$ em 12 meses)
   - *Mitigante:* Guidance de capex 2026 (R$ 3,3 bi) publicado e conhecido, sem surpresa
   - *Mitigante:* Prazo medio da divida de 85 meses e 93% de longo prazo

**4. Divida em substancia fora da linha de emprestimos (risco sacado ~R$ 2,2 bi; pre-pagamentos de exportacao)** — severidade medium, probabilidade medium-high. Gatilhos: T5.
   - *Mitigante:* Parte ja reconhecida no passivo (fornecedor risco sacado no balanco)
   - *Mitigante:* Pre-pagamentos com prazos alongados (ate jun/2033)
   - *Mitigante:* Liquidez de caixa de R$ 8,9 bi cobre folgadamente o curto prazo

**5. Prejuizo contabil de R$ 497 mm e cobertura de juros comprimida** — severidade low, probabilidade medium. Gatilhos: T2.
   - *Mitigante:* Prejuizo dirigido por itens nao-caixa: variacao negativa do valor justo de ativos biologicos (-R$ 764 mm no EBIT) e resultado financeiro
   - *Mitigante:* EBITDA de R$ 1,7 bi e geracao de caixa operacional positivos
   - *Mitigante:* Ausencia de covenants financeiros de manutencao (ITR nota 16.6) remove risco de vencimento antecipado por indice

## 7. Prêmio exigido

- **CDI, 13 anos:** +120 a +170 bps (Debenture domestica pos-swap 99,48% CDI (~equivalente CDI+ baixo), venc. 2039. Exijo premio sobre transmissoras AAA (CDI+80-110) pela ciclicidade de commodity, mesmo com escala nacional AAA(bra).)
- **IPCA, 13 anos:** +30 a +90 bps (vs NTN-B de prazo comparavel. Faixa PRESSUPOE debenture NAO incentivada (tributada). Se confirmada incentivada Lei 12.431 para PF, o spread minimo exigido cai (o beneficio de IR sobre o retorno nominal justifica ate spread proximo de zero ou levemente negativo vs NTN-B). Requer confirmacao do enquadramento.)

*Isto é o spread que se exigiria para o risco medido. Não é uma afirmação de que o spread praticado compensa — sem preço de secundário, essa segunda pergunta não tem resposta.*

## 8. Monitores

| ID | Tipo | Condição | Severidade | Ação |
|---|---|---|---|---|
| T1 | metric | `net_debt_to_ebitda > 3.5` [ifrs_adjusted] | medium | Rever para vies negativo; exigir premio adicional de spread sobre debentures Klabin |
| T2 | metric | `cash_to_st_debt < 1.5` [ifrs_adjusted] | medium | Investigar cronograma de rolagem e acesso a credito; reprecificar risco de liquidez |
| T3 | event | Queda relevante do preco da celulose de fibra curta (BHKP), principal driver do EBITDA de celulose e da margem consolidada | high | Remodelar EBITDA mid-cycle; testar alavancagem sob preco de celulose no vale do ciclo |
| T4 | event | Acao de rating: upgrade da Fitch (BB+ outlook positivo) para grau de investimento global, ou reversao da perspectiva | medium | Upgrade estreita spread exigido; reversao amplia. Reavaliar posicao relativa das debentures |
| T5 | event | Expansao do risco sacado (fornecedor risco sacado e risco sacado florestal, ~R$ 2,2 bi) e dos pre-pagamentos de exportacao - divida em substancia fora da linha de emprestimos | medium | Reclassificar como divida economica e recomputar alavancagem ajustada |
| T6 | event | Atraso ou estouro no capex de expansao/modernizacao (caldeira de Monte Alegre; ramp-up MP27/MP28; guidance capex 2026 R$ 3,3 bi) | medium | Alavancagem no patamar atual por mais tempo; rever T1 e a tese de desalavancagem |

## 9. Lacunas bloqueantes

- **Escrituras das debentures (numeros de emissao, series, ISIN/codigo B3, garantias, covenants especificos, enquadramento na Lei 12.431)** — O ITR identifica duas debentures diretas apenas por indexador e vencimento (uma em moeda nacional, taxa contratual IPCA+6,05% convertida por swap para 99,48% CDI, venc. 15/08/2039, saldo ~R$ 1.425 mm; outra em moeda estrangeira, contratual 114,65% CDI convertida por swap para USD+5,40%, venc. 19/03/2029, saldo ~R$ 1.005 mm), alem de debentures que lastreiam CRAs (IPCA+3,5% a IPCA+6,7694%). Sem as escrituras nao ha numero de emissao, codigo B3, garantia formal, covenants proprios nem confirmacao de enquadramento na Lei 12.431 -- o que impede instanciar os instrumentos e comparar carrego liquido de IR entre PF e PJ. A nota 16.5 indica que apenas BNDES, Finnvera e BID/IFC/JICA tem garantias reais; as demais linhas, incluindo debentures, sao quirografarias.
- **Preco/spread das debentures Klabin no mercado secundario (ANBIMA)** — Converte 'o spread que eu exigiria' em 'o spread ofertado compensa'. Sem o spread indicativo corrente contra CDI ou NTN-B, e sem o enquadramento tributario, a adequacao de preco fica em aberto.

## 10. Argumento contra a própria conclusão

O caso contra investir sem ressalva e material. Primeiro, a alavancagem confortavel de 3,1x esta medida perto do topo do ciclo de precos de celulose e papel-cartao; sobre EBITDA mid-cycle a alavancagem verdadeira e maior, e a apreciacao do real ja comprimiu o EBITDA em 10% a/a. Segundo, 84% da divida e em moeda estrangeira e a Companhia acaba de imprimir prejuizo e um FCF livre negativo de R$ 404 mm no trimestre, com capex de expansao ainda em curso -- a desalavancagem depende de preco de commodity, cambio e disciplina de capex, nenhum sob controle da empresa. Terceiro, ha divida em substancia fora da linha de emprestimos: risco sacado (~R$ 2,2 bi) e pre-pagamentos de exportacao, que a alavancagem manchete nao captura, e a propria divida liquida gerencial (R$ 24,0 bi) abate ~R$ 0,66 bi de derivativos que uma leitura conservadora (R$ 24,7 bi) mantem. Quarto, a ausencia de covenants financeiros -- boa para o risco de aceleracao -- e tambem ausencia de PROTECAO: o credor nao tem gatilho contratual se a alavancagem disparar. Esse caso perde, hoje, por tres razoes: o rating nacional AAA(bra) e o outlook positivo da Fitch em direcao ao grau de investimento global; a liquidez robusta e o perfil de vencimentos alongado que tornam a Companhia resiliente a um mercado de credito fechado; e o fato de o prejuizo ser nao-caixa. Mas perde por margem, e o veredito e conditional -- nao invest -- justamente porque o premio de spread precisa pagar a ciclicidade e a fraca protecao contratual, e isso so se verifica com o preco de secundario em maos.
