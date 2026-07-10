"""Contrato do agente de portfolio.

Divisao de trabalho, igual a do agente de credito:

    o agente PROPOE   ->  a que fatores cada emissor esta exposto (de um enum),
                          a tese, o que rebalancear e por que
    o Python CONFERE  ->  quanto do book cada fator carrega, e quais regras do
                          mandato foram violadas

Fase 1 (o que voce tem): agrupar por UNIDADE DE RISCO e por fator.
Fase 2 (isso serve a estrategia?): confrontar com o mandato.

A ordem importa. O teto de concentracao deve incidir sobre o fator, nao sobre o
nome: tres transmissoras AAA presas ao mesmo processo do TCU passam folgado num
teto por emissor e estouram num teto por fator. E, num book de derivativos, 4
opcoes compradas de SPCX contra 278 acoes vendidas nao sao duas posicoes -- sao
um trade. A unidade de risco nao e o instrumento.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .factors import is_instrument_level, resolve
from .mandate import Finding, Mandate, NavSeries, SecType


class Position(BaseModel):
    """Uma linha do book. `market_value` na moeda base, ja com multiplicador.

    Nao guarda quantidade x preco: bond tem multiplicador 10 (cotado em % do
    par, face 1.000) e opcao 100. Quem calcula valor por qty*price erra, e o
    erro passa silencioso.
    """

    issuer_key: str                       # CNPJ quando existe; senao, slug estavel
    issuer_name: str
    instrument_code: str | None = None    # "TRPLA3", "SPCX 250117C60"
    sec_type: SecType = "BOND"
    market_value: float                   # moeda base, positivo = comprado
    currency: str = "BRL"

    # Agrupamento. `underlying` reune opcao e hedge; `group_key` reune holding e
    # controlada (CSN e CSN Mineracao sao um grupo economico, nao dois).
    underlying: str | None = None
    group_key: str | None = None
    sector: str | None = None

    # Renda fixa. DUAS durations, porque sao dois riscos.
    #
    # `duration_years` e a duration de TAXA: quanto o preco anda quando a curva
    # de juros anda. Numa CDI+ e ~0 (o papel reseta a cada periodo); numa IPCA+
    # e a duration real cheia.
    #
    # `spread_duration_years` e a duration de SPREAD DE CREDITO: quanto o preco
    # anda quando o spread do emissor abre. Nas duas e ~o prazo do papel.
    #
    # Confundi-las e como um fundo "duration zero" acredita nao ter risco de
    # mercado: o DAP zera a primeira e nao toca na segunda.
    index: Literal["CDI", "IPCA", "PRE", "SELIC"] | None = None

    # Swap EMBUTIDO na escritura -- distinto do `hedge_of`/`dv01`, que e um DAP
    # em posicao separada. A debenture da Klabin e IPCA+6,05% no contrato e
    # 99,48% do CDI na economia; a 17a/18a da TAESA sao CDI no papel e IPCA na
    # substancia. `index` e o CONTRATUAL, `swap_to_index` o ECONOMICO. Como o
    # swap e intrinseco ao papel (o gestor nao o desfaz), `duration_years` ja
    # deve refletir a taxa POS-swap -- ~0 numa IPCA+ trocada por CDI, que passa a
    # se comportar como floater. Espelha `Instrument.swap_to_index` do lado do
    # credito, de onde este fato deveria vir.
    swap_to_index: Literal["CDI", "IPCA", "PRE", "SELIC"] | None = None

    duration_years: float | None = None
    spread_duration_years: float | None = None
    rating: str | None = None             # escala nacional
    incentivada_12431: bool | None = None
    subordinated: bool | None = None

    # Hedge. Um DAP (futuro de cupom de IPCA) vendido contra uma debenture
    # IPCA+ converte a exposicao a juro real em exposicao a CDI. `hedge_of`
    # aponta o `instrument_code` do papel coberto; `dv01` e a sensibilidade em
    # moeda base por 1 bp de taxa (negativa se vendido).
    #
    # Isto e o mesmo buraco que a TAESA expos: o indexador CONTRATUAL da 17a
    # emissao e CDI, mas um swap CDI<->IPCA inverte a exposicao economica.
    # `Position.index` diz o que esta na escritura; `effective_index` diz o que
    # o gestor realmente carrega.
    hedge_of: str | None = None
    dv01: float | None = None

    # Derivativos. Em MOEDA BASE, ja multiplicados pelo tamanho do contrato:
    # delta em R$ por 1% do subjacente nao se soma a delta em quantidade.
    delta: float | None = None            # exposicao equivalente ao subjacente
    vega: float | None = None             # variacao por 1 ponto de vol
    gamma: float | None = None
    theta: float | None = None            # por dia, negativo = sangra

    model_config = {"frozen": True}

    @property
    def is_hedge(self) -> bool:
        """Overlay de hedge: nao e exposicao a emissor nenhum.

        O 'emissor' de um DAP e a contraparte central da B3. Trata-lo como
        exposicao de credito inventaria um nome no book e diluiria toda
        concentracao, exatamente como fazia o caixa.
        """
        return self.hedge_of is not None

    @model_validator(mode="after")
    def _hedge_needs_dv01(self) -> Position:
        """Um hedge sem DV01 nao e um hedge -- e uma alegacao.

        Sem sensibilidade nao se calcula razao de cobertura, e a IPCA+ passaria
        por 'hedgeada' porque alguem escreveu `hedge_of` num campo.
        """
        if self.hedge_of is not None and self.dv01 is None:
            raise ValueError(
                f"{self.instrument_code or self.issuer_name}: `hedge_of` exige "
                f"`dv01`. Sem a sensibilidade, a cobertura do hedge e uma "
                f"afirmacao que nenhuma conta confere."
            )
        return self

    @model_validator(mode="after")
    def _derivative_needs_underlying(self) -> Position:
        """Um derivativo sem subjacente e invalido POR SI, nao so em carteira.

        Sem `underlying`, `risk_unit` cai no emissor e a opcao se separa do seu
        hedge: dois itens independentes cujo bruto soma, quando na verdade uma
        perna cancela a outra. A unidade de risco se perde em silencio.
        """
        if self.sec_type in ("OPT", "FUT") and not self.underlying:
            raise ValueError(
                f"{self.instrument_code or self.issuer_name}: derivativo exige "
                f"`underlying`. Sem ele, a opcao e seu hedge viram duas posicoes "
                f"independentes e a unidade de risco se perde."
            )
        return self

    @model_validator(mode="after")
    def _swap_coherent(self) -> Position:
        """Um swap troca DE um indexador PARA outro: exige `index`, e diferente."""
        if self.swap_to_index is None:
            return self
        if self.index is None:
            raise ValueError(
                f"{self.instrument_code or self.issuer_name}: `swap_to_index` "
                f"exige `index` (o indexador contratual de origem do swap)."
            )
        if self.swap_to_index == self.index:
            raise ValueError(
                f"{self.instrument_code or self.issuer_name}: `swap_to_index` "
                f"igual a `index` nao e swap -- omita-o."
            )
        return self

    @property
    def risk_unit(self) -> str:
        """A unidade em que o risco se move junto. Opcao e seu hedge sao uma so."""
        return self.underlying or self.issuer_key


class IssuerFactors(BaseModel):
    """A etiquetagem que o agente autora. Ids validados contra o registro.

    Este e o ponto onde o julgamento do modelo entra, e o unico. Ele decide que
    a ISA carrega TCU_RBSE; ele nao decide quanto isso pesa no book.
    """

    issuer_key: str
    factor_ids: list[str] = Field(min_length=1)
    rationale: str = Field(min_length=20)   # por que estes fatores, e nao outros

    @model_validator(mode="after")
    def _known_factors(self) -> IssuerFactors:
        for fid in self.factor_ids:
            resolve(fid)                     # levanta UnknownFactor
            # Indexador e atributo do INSTRUMENTO. A ISA tem uma debenture em
            # IPCA e outra em CDI; etiquetar o emissor como 'IPCA' contaria as
            # duas na exposicao a juros reais. `checks.py` deriva os fatores
            # macro de Position.index, e essa e a unica fonte deles.
            if is_instrument_level(fid):
                raise ValueError(
                    f"{fid!r} e fator de instrumento, nao de emissor. Ele e "
                    f"derivado de Position.index automaticamente; remova-o de "
                    f"factor_ids."
                )
        if len(set(self.factor_ids)) != len(self.factor_ids):
            raise ValueError("factor_ids duplicados")
        return self


class FactorExposure(BaseModel):
    factor_id: str
    label: str
    kind: str
    exposure: float           # moeda base
    share: float              # fracao do book
    issuers: list[str]

    model_config = {"frozen": True}


class RiskUnit(BaseModel):
    """Fase 1. O que se move junto."""

    key: str
    label: str
    gross: float
    net: float
    share: float              # do bruto
    instruments: list[str]

    model_config = {"frozen": True}


class PortfolioAssessment(BaseModel):
    """Raiz. Fase 1 = risk_units + factor_exposures. Fase 2 = findings."""

    schema_version: Literal["1.0"] = "1.0"
    as_of: date
    nav: float                              # patrimonio liquido, moeda base
    mandate: Mandate
    positions: list[Position]
    issuer_factors: list[IssuerFactors]

    # Insumos opcionais. A ausencia gera NOT_CHECKABLE, nunca "cumpre".
    nav_series: NavSeries | None = None
    excess_liquidity: float | None = None   # conta margeada
    previous_positions: list[Position] | None = None   # violacao ativa x passiva

    # Preenchidos por checks.py. Ficam no objeto para o parecer ser projecao.
    risk_units: list[RiskUnit] = []
    factor_exposures: list[FactorExposure] = []
    findings: list[Finding] = []

    # Autorais.
    thesis: str = Field(min_length=50)
    bear_case: str = Field(min_length=50)
    rebalance: list[str] = []

    @model_validator(mode="after")
    def _integrity(self) -> PortfolioAssessment:
        if self.nav <= 0:
            raise ValueError("nav deve ser positivo")

        # Caixa e hedge nao carregam fator de emissor: exigir etiqueta deles
        # produziria exposicao a um "emissor" que nao existe (o DAP e da
        # contraparte central da B3, nao de um devedor).
        pos_keys = {p.issuer_key for p in self.risk_positions}
        tagged = {f.issuer_key for f in self.issuer_factors}

        if len(tagged) != len(self.issuer_factors):
            raise ValueError("issuer_factors com issuer_key duplicado")

        # Emissor sem etiqueta e um buraco silencioso: sua exposicao nao entra
        # em fator nenhum e a concentracao real sai MENOR do que e. Exatamente
        # o modo de falha que este objeto existe para impedir.
        if faltando := pos_keys - tagged:
            raise ValueError(
                f"emissores sem etiqueta de fator: {sorted(faltando)}. Toda "
                f"posicao precisa de IssuerFactors, ou a concentracao por fator "
                f"sai subestimada."
            )
        if sobrando := tagged - pos_keys:
            raise ValueError(f"IssuerFactors sem posicao correspondente: {sorted(sobrando)}")

        # Um hedge tem que apontar para um papel que existe. `hedge_of` com
        # codigo errado produziria cobertura zero no papel real e um hedge
        # orfao contando como se cobrisse algo.
        codigos = {p.instrument_code for p in self.positions if p.instrument_code}
        for h in self.hedges:
            if h.hedge_of not in codigos:
                raise ValueError(
                    f"{h.instrument_code}: hedge_of={h.hedge_of!r} nao existe no "
                    f"book. Instrumentos: {sorted(codigos)}"
                )
            if h.hedge_of == h.instrument_code:
                raise ValueError(f"{h.instrument_code}: hedge de si mesmo")

        # Uma opcao sem gregas nao e avaliavel contra invariante de estrategia.
        # Nao levantamos aqui: `checks.py` reporta NOT_CHECKABLE, que e o
        # comportamento honesto. (O derivativo sem `underlying` ja e recusado
        # pelo validador de `Position`.)
        return self

    @property
    def risk_positions(self) -> list[Position]:
        """Caixa e overlay de hedge nao sao exposicao de credito.

        Contar caixa no bruto infla a alavancagem e DILUI toda concentracao: no
        book de vol, o SPCX aparecia como 56% do livro quando e a unica
        exposicao que existe. Caixa e governado por `risk.min_cash` e por
        `min_excess_liquidity`, nao por tetos de concentracao.

        Um DAP vendido contra uma IPCA+ tampouco e uma posicao: e a negacao de
        parte de outra. Some-lo ao bruto contaria duas vezes o mesmo risco.
        """
        return [p for p in self.positions
                if p.sec_type != "CASH" and not p.is_hedge]

    @property
    def hedges(self) -> list[Position]:
        return [p for p in self.positions if p.is_hedge]

    @property
    def gross(self) -> float:
        return sum(abs(p.market_value) for p in self.risk_positions)

    @property
    def net(self) -> float:
        return sum(p.market_value for p in self.risk_positions)

    @property
    def cash(self) -> float:
        return sum(p.market_value for p in self.positions if p.sec_type == "CASH")
