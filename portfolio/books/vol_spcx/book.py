"""O book de vol do IBKR: long vol em SPCX, delta-hedgeado com a acao.

Mesmo esquema, mesmo motor de regras do book de credito. E o argumento central
do PoC: a unidade de risco nao e o instrumento. `SPCX OPT` e `SPCX STK` sao UMA
posicao -- exatamente como as tres transmissoras presas ao TCU sao um fator, e
como o swap CDI<->IPCA da 17a da TAESA inverte o indexador contratual do papel.

Gregas em MOEDA BASE, ja multiplicadas pelo tamanho do contrato. Delta da acao
= o proprio valor de mercado (delta 1 por acao). Somar delta em quantidade com
delta em dinheiro e o mesmo erro de somar milhares com milhoes.
"""

from __future__ import annotations

from datetime import date

from ...mandate import (
    ConcentrationLimits,
    DrawdownLimits,
    Governance,
    Mandate,
    RiskLimits,
    StrategyInvariants,
    StrategyKind,
    Universe,
)
from ...schema import IssuerFactors, PortfolioAssessment, Position

SPCX = "slug:spcx"


def build(hedged: bool = True) -> PortfolioAssessment:
    """`hedged=False` remove o hedge: o mesmo book, sem as acoes vendidas.

    Serve para ver a regra morder. O mandato diz 'long vol delta-hedgeado';
    sem o hedge o vega continua positivo e a etiqueta 'long vol' continua
    verdadeira -- mas o delta sai da banda e o book vira direcional.
    """
    opcoes = Position(
        issuer_key=SPCX, issuer_name="SPCX", instrument_code="SPCX 4x C60",
        sec_type="OPT", underlying="SPCX", market_value=5_634.0, currency="USD",
        delta=41_900.0, vega=3_120.0, gamma=1_450.0, theta=-96.0,
    )
    acoes = Position(
        issuer_key=SPCX, issuer_name="SPCX", instrument_code="SPCX 278 sh",
        sec_type="STK", underlying="SPCX", market_value=-42_381.0, currency="USD",
        delta=-42_381.0, vega=0.0, gamma=0.0, theta=0.0,
    )
    caixa = Position(
        issuer_key="slug:caixa", issuer_name="Caixa USD", instrument_code="USD",
        sec_type="CASH", market_value=61_000.0, currency="USD",
        delta=0.0, vega=0.0, gamma=0.0, theta=0.0,
    )

    positions = [opcoes, acoes, caixa] if hedged else [opcoes, caixa]

    tags = [
        IssuerFactors(issuer_key=SPCX, factor_ids=["CONSTRUCAO_CIVIL"],
                      rationale=("Subjacente unico. Fator setorial e o do proprio "
                                 "ativo; o trade e sobre volatilidade, nao sobre "
                                 "direcao do setor.")),
    ]

    mandate = Mandate(
        name="Book de volatilidade — long gamma delta-neutro",
        as_of=date(2026, 7, 9),
        base_currency="USD",
        strategy=StrategyKind.LONG_VOL_DELTA_HEDGED,
        # Sem estas duas linhas o mandato nao compila: 'delta-hedgeado' e
        # 'long vol' seriam rotulos que nenhuma conta confere.
        invariants=StrategyInvariants(
            net_delta_band=(-0.05, 0.05),   # ±5% do NAV
            min_vega=0.0,                   # comprado em vol, por definicao
            max_theta_burn=0.002,           # sangra no maximo 20 bps/dia
        ),
        universe=Universe(sec_types=["OPT", "STK", "CASH"], currencies=["USD"],
                          min_rating=None, forbid_unrated=False),
        # Book de um subjacente so: um teto por unidade de risco menor que 100%
        # seria inatingivel por construcao, e a "violacao" resultante nao diria
        # nada sobre o book -- diria que o mandato foi mal escrito.
        concentration=ConcentrationLimits(max_per_issuer=1.0, max_per_factor=1.0,
                                          max_per_risk_unit=1.0),
        risk=RiskLimits(duration_band=None, max_gross_leverage=1.5,
                        min_excess_liquidity=0.10),
        drawdown=DrawdownLimits(max_drawdown=0.08),
        governance=Governance(rebalance="daily", soft_margin=0.10),
    )

    return PortfolioAssessment(
        as_of=date(2026, 7, 9),
        nav=100_000.0,
        excess_liquidity=38_000.0,
        mandate=mandate,
        positions=positions,
        issuer_factors=tags,
        thesis=("Long gamma em SPCX financiado por theta, com o delta neutralizado "
                "pela venda da acao. A tese e sobre a volatilidade realizada superar "
                "a implicita, e nao sobre a direcao do papel."),
        bear_case=("Se a vol realizada ficar abaixo da implicita, o theta consome a "
                   "posicao sem que o gamma pague. O hedge diario ainda gera custo de "
                   "transacao que nenhuma grega captura."),
        rebalance=["rehedge diario do delta ao fechamento"],
    )
