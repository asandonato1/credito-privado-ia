"""Book semente do fundo de credito CDI.

ESTADO: semente. Contem apenas emissores para os quais existe um
`CreditOpinion` VERIFICADO (exit 0 no `credit.ingest`). Nenhuma posicao entra
aqui sem analise por tras -- e o que separa este book de uma planilha.

A ISA Energia esta. As demais entram conforme os documentos forem baixados e o
`credit-analyst-debentures` rodar sobre eles. Ver `EMISSORES.md`.

Duas licoes que o proprio book demonstra:

1. A 22a emissao da ISA (IPCA+6,46%) so e elegivel PORQUE ha um DAP vendido
   contra ela. Retire o hedge e `universe.require_hedge` acusa, e o indexador
   efetivo do papel volta a ser IPCA.

2. A TRPLA3 entra com `index=None`. Nao e desleixo: a analise verificada da ISA
   registrou os termos da TRPLA3 como lacuna -- o release nao traz a escritura.
   Um fundo que so admite CDI+ e IPCA+ hedgeada NAO pode afirmar que a TRPLA3 e
   elegivel. `checks.py` devolve `NAO AVALIAVEL`, e essa e a resposta certa.
   Preencher `index="IPCA"` por conveniencia seria inventar um fato.
"""

from __future__ import annotations

from datetime import date

from ...schema import IssuerFactors, PortfolioAssessment, Position
from .mandato import build as build_mandate

# CNPJ confirmado na analise verificada. A chave nunca e o nome nem o ticker:
# a ISA e "ISA Energia Brasil", "ISA CTEEP", "CTEEP" e "Transmissao Paulista".
ISA = "02.998.611/0001-04"
KLABIN = "89.637.490/0001-45"

# DV01 de uma IPCA+ = duration_real x valor de mercado x 1bp.
# 8,4 anos x R$ 1.200.000 x 1e-4 = R$ 1.008 por bp.
_ISAE22_DV01 = 8.4 * 1_200_000 * 1e-4


def build() -> PortfolioAssessment:
    positions = [
        # Incentivada, IPCA+6,46%, -87 bps vs NTN-B 40. Duration real cheia;
        # o DAP abaixo a converte, economicamente, num papel CDI+.
        Position(issuer_key=ISA, issuer_name="ISA Energia", instrument_code="ISAE22",
                 sec_type="BOND", market_value=1_200_000, index="IPCA",
                 duration_years=8.4,           # duration de TAXA (juro real)
                 spread_duration_years=8.4,    # o DAP nao toca esta
                 rating="AAA(bra)", incentivada_12431=True,
                 sector="transmissao", subordinated=False),

        # O hedge. Vendido: DV01 negativo. Razao de cobertura = 1,00.
        Position(issuer_key="slug:b3-ccp", issuer_name="B3 (contraparte central)",
                 instrument_code="DAP F31", sec_type="FUT", underlying="DAP",
                 market_value=0.0,            # futuro: MTM diario, sem principal
                 hedge_of="ISAE22", dv01=-_ISAE22_DV01, currency="BRL"),

        # A TRPLA3 que voce pediu. Os termos sao lacuna registrada na analise
        # verificada da ISA: indexador, garantia e enquadramento na 12.431 nao
        # constam do release. Entra com o que se sabe, e nada alem.
        Position(issuer_key=ISA, issuer_name="ISA Energia", instrument_code="TRPLA3",
                 sec_type="BOND", market_value=700_000,
                 index=None, duration_years=None, spread_duration_years=None,
                 rating="AAA(bra)", incentivada_12431=None,
                 sector="transmissao", subordinated=None),

        # Klabin: debenture IPCA+6,05% trocada por 99,48% do CDI na propria
        # escritura (swap de juros, Nota 16 do ITR 1T26, verificado no parecer).
        # O swap e INTRINSECO ao papel, nao um DAP a parte: por isso entra com
        # `swap_to_index="CDI"` e `duration_years=0` (taxa pos-swap, floater), e
        # NAO exige um hedge de DAP -- diferente da ISA acima. `effective_index`
        # a conta sob o teto de CDI, nao de IPCA. spread_duration ~ prazo ate
        # 2039, estimativa de modelagem (a escritura nao foi lida; incentivada
        # e garantia ficam como lacuna, herdadas do parecer).
        Position(issuer_key=KLABIN, issuer_name="Klabin", sector="papel e celulose",
                 instrument_code="KLBN Deb. 99,48%CDI 2039",
                 sec_type="BOND", market_value=1_500_000,
                 index="IPCA", swap_to_index="CDI",
                 duration_years=0.0,            # taxa POS-swap: comporta-se como CDI+
                 spread_duration_years=9.0,     # risco de spread ate 2039; o swap nao toca
                 rating="AAA(bra)", incentivada_12431=None,
                 subordinated=False),

        Position(issuer_key="slug:caixa", issuer_name="Caixa", instrument_code="CDI over",
                 sec_type="CASH", market_value=16_600_000, currency="BRL"),
    ]

    tags = [
        IssuerFactors(
            issuer_key=ISA,
            factor_ids=["TCU_RBSE", "TRANSMISSAO_RAP", "ANEEL_REVISAO_TARIFARIA",
                        "ANEEL_ATRASO_OBRA"],
            rationale=("Transmissora com RAP contratada; ativos pre-2000 sujeitos ao "
                       "componente financeiro da RBSE (TC 012.715/2017-4, gatilho T3 da "
                       "analise verificada). Obras Serra Dourada e Itatiaia com risco de "
                       "atraso de energizacao."),
        ),
        IssuerFactors(
            issuer_key=KLABIN,
            factor_ids=["FX_USD"],
            rationale=("Divida em USD (debenture 114,65% CDI trocada por USD+5,40%, CRA "
                       "IPCA->USD) e swaps cambiais de nocional US$ 1,6 bi; hedge natural "
                       "parcial pelas exportacoes de celulose. Fator distinto do da ISA, "
                       "o que sustenta a diversificacao por fator do mandato."),
        ),
    ]

    return PortfolioAssessment(
        as_of=date(2026, 7, 9),
        nav=20_000_000,
        mandate=build_mandate(),
        positions=positions,
        issuer_factors=tags,
        thesis=("Book semente. A tese do fundo e capturar spread de credito high grade "
                "sem correr juro real nem juro nominal: as IPCA+ entram pelo spread da "
                "incentivada e saem do risco de taxa pela venda de DAP. O que sobra, e "
                "o que se cobra do gestor, e a duration de spread."),
        bear_case=("A duration de taxa proxima de zero cria a ilusao de um fundo sem "
                   "risco de mercado. Nao ha: sobra a duration de spread, que o DAP nao "
                   "cobre e que se realiza justamente quando a liquidez some. Em 2020 e "
                   "em 2015 o spread da classe abriu com o mercado fechado, e nenhum "
                   "hedge de juro protegeu ninguem."),
        rebalance=["obter a escritura da TRPLA3 antes de qualquer aumento de posicao",
                   "diversificar para fora do fator TCU_RBSE ao adicionar novos nomes"],
    )
