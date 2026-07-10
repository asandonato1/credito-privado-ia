"""O mandato, tipado. E os vereditos que ele admite.

A ideia que organiza este modulo: **nem toda regra de mandato e verificavel com
a mesma coisa**. Tratar as tres classes como iguais e o convite para o agente se
pronunciar sobre alpha sem ter serie de retornos.

    SNAPSHOT  -- basta o retrato de hoje: elegibilidade, concentracao, rating,
                 duration, alavancagem, gregas. E uma conta sobre `positions`.
    SERIES    -- exige historico: alpha sobre o benchmark, tracking error,
                 information ratio, drawdown. Sem `NavSeries`, NAO E AVALIAVEL.
    JUDGMENT  -- exige leitura: "esta posicao serve a estrategia?". O agente
                 responde, mas ancorado em invariantes que o Python testa.

Dai o quarto veredito, `NOT_CHECKABLE`, ao lado de PASS/BREACH/WARN. E o
`DataGap` do agente de credito, um nivel acima: omitir e permitido, omitir em
silencio nao. Um mandato que exige 200 bps de alpha e um objeto sem serie de
NAV produzem "nao avaliavel: falta NavSeries", nunca "cumpre".
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator

# Escala nacional brasileira, do melhor para o pior. Comparacao de rating e
# ordinal, nunca lexicografica: como string, "AA-(bra)" < "A+(bra)" e falso.
RATING_ORDER: tuple[str, ...] = (
    "AAA(bra)", "AA+(bra)", "AA(bra)", "AA-(bra)",
    "A+(bra)", "A(bra)", "A-(bra)",
    "BBB+(bra)", "BBB(bra)", "BBB-(bra)",
    "BB+(bra)", "BB(bra)", "BB-(bra)",
    "B+(bra)", "B(bra)", "B-(bra)",
    "CCC(bra)", "CC(bra)", "C(bra)", "D(bra)",
)
_RANK = {r: i for i, r in enumerate(RATING_ORDER)}


def rating_rank(rating: str) -> int:
    if rating not in _RANK:
        raise ValueError(f"rating {rating!r} fora da escala nacional: "
                         f"{', '.join(RATING_ORDER)}")
    return _RANK[rating]


SecType = Literal["BOND", "STK", "OPT", "FUT", "CASH"]


# --------------------------------------------------------------------------
# Vereditos
# --------------------------------------------------------------------------

class Verdict(str, Enum):
    PASS = "cumpre"
    WARN = "atencao"            # dentro do limite, margem fina
    BREACH = "violacao"
    NOT_CHECKABLE = "nao avaliavel"   # falta o dado; nao e "cumpre"


class Scope(str, Enum):
    SNAPSHOT = "snapshot"
    SERIES = "serie"
    JUDGMENT = "julgamento"


class Finding(BaseModel):
    """Produzido por `checks.py`, nunca escrito pelo agente."""

    rule: str
    subject: str
    scope: Scope
    verdict: Verdict
    observed: float | None = None
    limit: float | None = None
    contributors: list[str] = []
    note: str = ""
    missing: list[str] = []     # o que faltou, quando NOT_CHECKABLE

    model_config = {"frozen": True}

    @property
    def fails(self) -> bool:
        return self.verdict is Verdict.BREACH


# --------------------------------------------------------------------------
# Estrategia: prosa vira invariante
# --------------------------------------------------------------------------

class StrategyKind(str, Enum):
    CREDIT_CARRY = "credit_carry"                   # carrego de credito privado
    CREDIT_RELATIVE_VALUE = "credit_relative_value"
    LONG_VOL_DELTA_HEDGED = "long_vol_delta_hedged"
    SHORT_VOL = "short_vol"
    DIRECTIONAL_EQUITY = "directional_equity"


class StrategyInvariants(BaseModel):
    """O que torna "delta-hedgeado" uma afirmacao TESTAVEL.

    Sem isto, `strategy: long_vol_delta_hedged` e uma etiqueta que ninguem
    confere: um book long vol cujo delta liquido saiu da banda nao e long vol,
    e direcional -- e o mandato foi violado sem que ninguem reclamasse.
    """

    net_delta_band: tuple[float, float] | None = None   # fracao do NAV
    min_vega: float | None = None                       # > 0 exige comprado em vol
    max_vega: float | None = None
    max_gamma_abs: float | None = None
    max_theta_burn: float | None = None      # theta/dia como fracao do NAV, positivo

    @model_validator(mode="after")
    def _ordered(self) -> StrategyInvariants:
        if self.net_delta_band and self.net_delta_band[0] > self.net_delta_band[1]:
            raise ValueError("net_delta_band invalida")
        if (self.min_vega is not None and self.max_vega is not None
                and self.min_vega > self.max_vega):
            raise ValueError("min_vega > max_vega")
        return self


# --------------------------------------------------------------------------
# Blocos do mandato
# --------------------------------------------------------------------------

class Universe(BaseModel):
    """Elegibilidade. O que pode entrar na carteira, antes de qualquer limite."""

    sec_types: list[SecType] = ["BOND"]
    indices: list[str] = []                  # vazio = sem restricao
    currencies: list[str] = ["BRL"]
    min_rating: str | None = "A-(bra)"
    # Vetos nomeados. Existem porque a ausencia de um limite numerico nao
    # significa permissao: "nao compramos subordinada" nao e um teto de 0%.
    forbid_subordinated: bool = False
    forbid_unrated: bool = True
    min_issue_size_mm: float | None = None
    min_position_size: float | None = None   # evita rebalanceamento inexequivel

    # Indexadores admitidos APENAS com hedge. Um fundo indexado ao CDI pode
    # comprar uma IPCA+ desde que venda o juro real (DAP) contra ela. Sem esta
    # regra, "admite IPCA+ com hedge" e uma frase, e uma IPCA+ nua entraria no
    # book passando por todos os outros limites.
    require_hedge_for_indices: list[str] = []
    hedge_ratio_band: tuple[float, float] = (0.90, 1.10)

    @model_validator(mode="after")
    def _valid_rating(self) -> Universe:
        if self.min_rating:
            rating_rank(self.min_rating)
        lo, hi = self.hedge_ratio_band
        if not 0 <= lo <= hi:
            raise ValueError("hedge_ratio_band invalida")
        if self.require_hedge_for_indices and "FUT" not in self.sec_types:
            raise ValueError(
                "require_hedge_for_indices exige 'FUT' em sec_types: o hedge tem "
                "de poder existir no book que o mandato permite"
            )
        return self


class ConcentrationLimits(BaseModel):
    max_per_issuer: float = 0.25
    max_per_factor: float = 0.35
    max_per_group: float | None = None       # grupo economico: CSN + CSN Mineracao
    max_per_sector: float | None = None
    index_caps: dict[str, float] = {}
    # Unidade de risco de um book de derivativos: opcao e hedge somam num so.
    max_per_risk_unit: float | None = None

    @model_validator(mode="after")
    def _coherent(self) -> ConcentrationLimits:
        for name, v in (("max_per_issuer", self.max_per_issuer),
                        ("max_per_factor", self.max_per_factor)):
            if not 0 < v <= 1:
                raise ValueError(f"{name} deve estar em (0, 1]")
        # Um emissor sozinho ja carrega todos os seus fatores: um teto por fator
        # menor que o teto por emissor e inatingivel por construcao.
        if self.max_per_factor < self.max_per_issuer:
            raise ValueError(
                "max_per_factor < max_per_issuer e inconsistente: um emissor no "
                "seu limite ja violaria o limite do proprio fator"
            )
        for idx, cap in self.index_caps.items():
            if not 0 < cap <= 1:
                raise ValueError(f"index_caps[{idx}] fora de (0, 1]")
        return self


class RiskLimits(BaseModel):
    """Duas durations, dois limites.

    `duration_band` governa a duration de TAXA, medida DEPOIS do hedge. Um
    fundo CDI quer isso perto de zero.

    `max_spread_duration` governa a duration de SPREAD DE CREDITO, que o DAP
    nao toca. E o risco de mercado que sobra num fundo "duration zero", e o que
    o gestor de credito de fato corre: se o spread da classe abrir 100 bps, um
    book com 3 anos de spread duration perde ~3%. Deixar este limite em None
    nao torna o risco inexistente -- torna-o invisivel.
    """

    duration_band: tuple[float, float] | None = (2.0, 6.0)
    max_spread_duration: float | None = None
    max_gross_leverage: float | None = None      # exposicao bruta / NAV
    min_excess_liquidity: float | None = None    # fracao do NAV (conta margeada)
    min_cash: float | None = None

    @model_validator(mode="after")
    def _ordered(self) -> RiskLimits:
        if self.duration_band and self.duration_band[0] >= self.duration_band[1]:
            raise ValueError("duration_band invalida: lo >= hi")
        return self


class Benchmark(BaseModel):
    """Tudo aqui exige serie de retornos. Nada disto se le num retrato."""

    id: str                                   # "CDI", "IMA-B 5", "IHFA"
    excess_return_target_bps: float | None = None   # o "alpha minimo"
    tracking_error_max_bps: float | None = None
    min_information_ratio: float | None = None
    window_days: int = 252


class DrawdownLimits(BaseModel):
    max_drawdown: float | None = None         # fracao positiva, ex. 0.08
    target_vol_annual: float | None = None


class TaxPolicy(BaseModel):
    investor: Literal["PF", "PJ"] = "PF"
    min_incentivada_share: float | None = None


class Governance(BaseModel):
    """A distincao que quase todo sistema esquece.

    Uma violacao PASSIVA (o mercado mexeu e o limite estourou) e tratada com
    prazo de cura. Uma violacao ATIVA (voce comprou e estourou) e proibida.
    So se distingue comparando com o retrato anterior -- por isso `checks.py`
    aceita um `previous` opcional e, sem ele, diz que nao sabe.
    """

    cure_days: int = 5
    rebalance: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly"
    soft_margin: float = 0.10        # a que distancia do limite ja se avisa


class Mandate(BaseModel):
    """A estrategia, tipada. O agente nao a interpreta -- ele a executa."""

    name: str
    as_of: date | None = None
    base_currency: str = "BRL"

    strategy: StrategyKind
    invariants: StrategyInvariants = StrategyInvariants()

    universe: Universe = Universe()
    concentration: ConcentrationLimits = ConcentrationLimits()
    risk: RiskLimits = RiskLimits()
    benchmark: Benchmark | None = None
    drawdown: DrawdownLimits = DrawdownLimits()
    tax: TaxPolicy = TaxPolicy()
    governance: Governance = Governance()

    @model_validator(mode="after")
    def _strategy_needs_its_invariants(self) -> Mandate:
        """Uma estrategia cujo nome promete uma propriedade precisa declarar
        como ela se mede. Senao o nome nao obriga a nada."""
        if self.strategy is StrategyKind.LONG_VOL_DELTA_HEDGED:
            inv = self.invariants
            if inv.net_delta_band is None or inv.min_vega is None:
                raise ValueError(
                    "long_vol_delta_hedged exige invariants.net_delta_band e "
                    "invariants.min_vega: sem eles, 'delta-hedgeado' e 'long vol' "
                    "sao rotulos que nenhuma conta confere"
                )
        if self.strategy is StrategyKind.SHORT_VOL and self.invariants.max_vega is None:
            raise ValueError("short_vol exige invariants.max_vega (vega <= 0)")
        return self


# --------------------------------------------------------------------------
# Serie de retornos: o insumo das regras de escopo SERIES
# --------------------------------------------------------------------------

class NavSeries(BaseModel):
    """Retornos diarios do portfolio e do benchmark, alinhados.

    Opcional de proposito. Sem ela, alpha/TE/IR/drawdown saem NOT_CHECKABLE
    com `missing=['NavSeries']` -- e nunca "cumpre".
    """

    dates: list[date] = Field(min_length=2)
    portfolio_returns: list[float]
    benchmark_returns: list[float] | None = None

    @model_validator(mode="after")
    def _aligned(self) -> NavSeries:
        n = len(self.dates)
        if len(self.portfolio_returns) != n:
            raise ValueError("portfolio_returns desalinhado com dates")
        if self.benchmark_returns is not None and len(self.benchmark_returns) != n:
            raise ValueError("benchmark_returns desalinhado com dates")
        return self
