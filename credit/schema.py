"""Contrato de dados entre o agente de credito e os agentes a jusante.

Principio de projeto: o LLM emite FATOS CITADOS e JULGAMENTOS QUALITATIVOS.
Nunca indices. Nao existe campo neste esquema onde se possa escrever um
quociente. Toda razao e funcao Python sobre os fatos (ver metrics.py).

Isso nao e pedantismo. No relatorio da ISA 1T26 o agente estimou o EBITDA
12m consolidado (nao publicado) e dividiu a divida liquida por ele, chegando
a "~3,9x". O rotulo [E] salvou a leitura humana, mas sobreviveria a uma
parafrase por um segundo agente? Aqui o numero simplesmente nao e expressavel.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


# --------------------------------------------------------------------------
# Vocabulario controlado
# --------------------------------------------------------------------------

class AccountingBasis(str, Enum):
    """A ISA reporta SEIS cortes de EBITDA. Comparar entre bases e o erro
    silencioso mais caro da analise de credito: a alavancagem gerencial
    (3,72x) e a consolidada (~3,9x) medem coisas diferentes.

    Nao e uma peculiaridade do setor eletrico. A CSN calcula a margem sobre
    uma "Receita Liquida Ajustada" que consolida 100% da CSN Mineracao e
    37,49% da MRS -- enquanto o balanco do ITR e IFRS puro. A alavancagem
    manchete de 3,36x nasce da base gerencial; dividi-la pelo patrimonio do
    ITR mistura dois universos de consolidacao.
    """

    REGULATORY = "regulatory"                # MCSE/ANEEL, consolidado
    REGULATORY_CVM156 = "regulatory_cvm156"  # + equivalencia patrimonial
    REGULATORY_JV = "regulatory_jv"          # + controladas em conjunto
    IFRS = "ifrs"                            # DFs auditadas, consolidacao societaria
    IFRS_CVM156 = "ifrs_cvm156"
    IFRS_ADJUSTED = "ifrs_adjusted"          # IFRS +/- itens nao recorrentes
    # Consolidacao proporcional gerencial: o emissor soma fatias de coligadas
    # que a norma manda equivaler. E a base das manchetes da CSN.
    MANAGERIAL_PROPORTIONAL = "managerial_proportional"
    MANAGERIAL_COVENANT = "managerial_covenant"  # metodologia do credor


class Provenance(BaseModel):
    """Sem pagina, o fato nao existe."""

    document: str                 # "Earnings Release 1T26"
    page: int = Field(gt=0)
    section: str | None = None
    quote: str | None = None      # trecho literal, quando curto

    model_config = {"frozen": True}


class Fact(BaseModel):
    """Numero LIDO de um documento. `basis` e implicitamente 'reported' --
    nao ha outra opcao, por construcao."""

    key: str                      # "net_debt", "ebitda", "interest_expense"
    value: float
    currency: str = "BRL"
    scale: Literal["units", "thousands", "millions"] = "millions"
    period: str                   # "1T26", "LTM_1T26", "2025-12-31"
    accounting_basis: AccountingBasis
    provenance: Provenance

    model_config = {"frozen": True}


class ReportedMetric(BaseModel):
    """Um INDICE publicado pelo proprio emissor. E fato, nao calculo.

    O principio "o LLM nao computa quocientes" nao implica "quocientes nao
    existem". Quando o release diz "a divida liquida sobre EBITDA ficou em
    4,2x", isso e um numero reportado, citavel e verificavel -- e e o numero
    mais importante do documento. Proibi-lo de entrar no esquema o empurra
    para a prosa, que e exatamente o lugar de onde ele nao deve sair.

    Classe separada de `Fact` de proposito: se um quociente fosse um Fact,
    `metrics._ratio` poderia usa-lo como numerador. Aqui nao pode.

    `definition_note` e obrigatorio quando o emissor usa uma base propria --
    o 4,2x da TAESA e sobre EBITDA proporcional 12m, que nao reconstruimos a
    partir dos componentes publicados. Sem a nota, a divergencia entre o
    indice reportado e o calculado seria atribuida a erro, e nao a definicao.
    """

    key: str                      # deve casar o nome de uma funcao de metrics.py
    value: float
    period: str
    accounting_basis: AccountingBasis
    definition_note: str | None = None
    provenance: Provenance

    model_config = {"frozen": True}

    @property
    def decimals(self) -> int:
        """Casas decimais publicadas. Define a tolerancia de arredondamento:
        3,72 reportado e 3,718 calculado concordam; a diferenca e o arredondamento."""
        s = f"{self.value!r}"
        return len(s.split(".")[1]) if "." in s else 0


class Estimate(BaseModel):
    """Quando o dado nao esta no documento e o analista precisa dele.

    Exige derivacao textual e intervalo. Um `Estimate` NUNCA entra num
    calculo de metrics.py sem que o chamador passe allow_estimates=True.
    """

    key: str
    low: float
    high: float
    currency: str = "BRL"
    scale: Literal["units", "thousands", "millions"] = "millions"
    period: str
    accounting_basis: AccountingBasis
    derivation: str = Field(min_length=20)  # como chegou ao intervalo
    why_not_reported: str                   # por que nao ha fato

    @model_validator(mode="after")
    def _ordered(self) -> Estimate:
        if self.low > self.high:
            raise ValueError("low > high")
        return self

    model_config = {"frozen": True}


# --------------------------------------------------------------------------
# Emissor e instrumentos
# --------------------------------------------------------------------------

def _cnpj_is_valid(raw: str) -> bool:
    digits = [int(c) for c in raw if c.isdigit()]
    if len(digits) != 14 or len(set(digits)) == 1:
        return False
    for size in (12, 13):
        weights = [(i % 8) + 2 for i in range(size - 1, -1, -1)]
        total = sum(d * w for d, w in zip(digits[:size], weights))
        check = (total * 10) % 11 % 10
        if check != digits[size]:
            return False
    return True


class Issuer(BaseModel):
    """Chaveado por CNPJ. Nome e ticker sao atributos MUTAVEIS.

    A mesma emissora e ISA Energia Brasil, ISA CTEEP, CTEEP e Transmissao
    Paulista; negocia como ISAE3/ISAE4, antes TRPL3/TRPL4; e sua debenture
    e TRPLA3, com a raiz do nome antigo. Um crawler que chaveie por nome
    fragmenta a mesma empresa em quatro.
    """

    cnpj: str | None = None       # None = nao confirmado; JAMAIS inventar
    legal_name: str
    aliases: list[str] = []
    tickers: list[str] = []
    sector: str

    @model_validator(mode="after")
    def _check_cnpj(self) -> Issuer:
        if self.cnpj is not None and not _cnpj_is_valid(self.cnpj):
            raise ValueError(f"CNPJ invalido (digito verificador): {self.cnpj}")
        return self


class Guarantee(str, Enum):
    QUIROGRAFARIA = "quirografaria"
    REAL = "real"
    FIDEJUSSORIA = "fidejussoria"
    UNKNOWN = "unknown"           # nao lido na escritura -- default honesto


class Instrument(BaseModel):
    """Uma emissao. Campos None significam NAO DISPONIVEL, nunca 'suposto'."""

    code: str | None = None       # "TRPLA3" -- mnemonico B3
    isin: str | None = None
    issue_number: int | None = None

    # Identificador DESCRITIVO, para a emissao caracterizada so pela economia.
    # O ITR da Klabin descreve "Debentures IPCA + 6,05% -> 99,48% CDI, venc.
    # 2039, R$ 1,4 bi" sem dar code, ISIN nem numero de emissao. Antes, o
    # esquema exigia um dos tres e o agente perdia a emissao inteira (emitia
    # `instruments: []`) para nao inventar um codigo. Um `label` resolve isso
    # SEM abrir a porta para fabricacao: um code/ISIN inventado se passa por
    # registro autoritativo (implica uma consulta a B3/ANBIMA que nunca houve),
    # enquanto um label e, na cara, uma descricao do que foi lido. A regra:
    # code/isin/issue_number sao identificadores DE REGISTRO (nunca supostos);
    # label e a descricao de ultimo recurso, aceita justamente por nao fingir
    # ser registro.
    label: str | None = None      # "Debentures IPCA+6,05% (swap 99,48% CDI) 2039"

    series: int | None = None
    amount_mm: float | None = None
    index: Literal["CDI", "IPCA", "PRE", "SELIC"] | None = None

    # Swap embutido na escritura. Distinto do hedge por DAP (que e uma posicao
    # a parte): aqui a propria emissao troca o indexador. A 17a e a 18a da TAESA
    # sao CDI na escritura e IPCA na economia; a debenture da Klabin e IPCA+6,05%
    # trocada por 99,48% do CDI. `index` e o CONTRATUAL; `swap_to_index` e o
    # economico. `swap_note` guarda a economia verbatim ("-> 99,48% CDI"), sem
    # forcar uma decomposicao numerica que o documento nem sempre da limpa.
    # `effective_index` e o que o agente de portfolio consome para saber qual
    # fator macro (CDI vs IPCA) de fato dirige o papel.
    swap_to_index: Literal["CDI", "IPCA", "PRE", "SELIC"] | None = None
    swap_note: str | None = None

    # Taxa contratual: 646.0 = IPCA + 6,46%.
    spread_bps: float | None = None

    # Spread contra um titulo publico comparavel. E outra coisa: a 22a da ISA
    # paga IPCA+6,46% E negocia a -87 bps da NTN-B 40. Sem os dois campos, a
    # comparacao tributaria de uma incentivada nao tem insumo -- e um spread
    # negativo contra o soberano seria lido como caro quando, liquido de IR
    # para PF, e atraente (ver credit/tax.py).
    benchmark: str | None = None             # "NTN-B 2040"
    benchmark_spread_bps: float | None = None

    maturity: date | None = None
    tenor_years: float | None = None
    amortization: str | None = None          # "bullet", "anual a partir de..."
    guarantee: Guarantee = Guarantee.UNKNOWN
    incentivada_12431: bool | None = None    # None = nao estabelecido != False
    covenant_ids: list[str] = []

    @property
    def effective_index(self) -> str | None:
        """O indexador que de fato dirige o papel. Um swap na escritura o
        sobrepoe ao contratual; sem swap, e o proprio `index`."""
        return self.swap_to_index or self.index

    @model_validator(mode="after")
    def _identifiable(self) -> Instrument:
        has_label = bool(self.label and self.label.strip())
        if not any((self.code, self.isin, self.issue_number, has_label)):
            raise ValueError(
                "instrumento sem identificacao: informe code, isin ou "
                "issue_number (registro), ou ao menos um `label` descritivo"
            )
        if self.benchmark_spread_bps is not None and not self.benchmark:
            raise ValueError("benchmark_spread_bps exige nomear o benchmark")
        return self

    @model_validator(mode="after")
    def _swap_coherent(self) -> Instrument:
        if self.swap_to_index is None:
            return self
        if self.index is None:
            raise ValueError(
                "swap_to_index exige `index`: nao se troca a partir de um "
                "indexador contratual desconhecido"
            )
        if self.swap_to_index == self.index:
            raise ValueError(
                "swap_to_index igual a index nao e swap: omita swap_to_index"
            )
        return self


class CovenantStatus(str, Enum):
    COMPLIANT = "compliant"
    BREACHED = "breached"
    WAIVED = "waived"             # descumprido, com carta de abstencao
    UNKNOWN = "unknown"


class Covenant(BaseModel):
    """Testavel por maquina: metric_key + operador + limiar.

    O achado da ISA -- DL/EBITDA 3,72x contra teto de 3,0x do BNDES, sob
    waiver, enterrado na pagina 42 -- e exatamente isto, e um humano lendo
    o release em 20 minutos nao encontra.

    `threshold` e opcional porque a alternativa e pior. A CSN divulga que os
    contratos preveem vencimento antecipado "caso o indicador de divida
    liquida sobre o EBITDA atinja os patamares previstos em referidos
    contratos" -- sem dizer quais. Um covenant existente e nao quantificado e
    um FATO sobre o credito, e proibi-lo no esquema so cria o incentivo de
    inventar um limiar plausivel. Preferimos registrar a ignorancia:
    `threshold=None` propaga para `check_covenants` como "limiar nao
    divulgado", e a lacuna aparece no parecer em vez de sumir num numero.
    """

    id: str
    creditor: str                            # "BNDES"
    metric_key: str                          # "net_debt_to_ebitda"
    operator: Literal["<=", ">=", "<", ">"]
    threshold: float | None = None           # None = existe, nao divulgado
    threshold_note: str | None = None        # obrigatorio se threshold is None
    accounting_basis: AccountingBasis
    test_frequency: Literal["quarterly", "annual"]
    debt_scope_mm: float | None = None       # divida sujeita a este covenant
    status: CovenantStatus = CovenantStatus.UNKNOWN
    waiver_note: str | None = None
    provenance: Provenance

    @model_validator(mode="after")
    def _waiver_explained(self) -> Covenant:
        if self.status is CovenantStatus.WAIVED and not self.waiver_note:
            raise ValueError("status WAIVED exige waiver_note")
        if self.threshold is None and not self.threshold_note:
            raise ValueError(
                "threshold ausente exige threshold_note citando onde o emissor "
                "reconhece o covenant sem quantifica-lo"
            )
        if self.threshold is None and self.status is CovenantStatus.BREACHED:
            raise ValueError("nao se declara quebra de um limiar desconhecido")
        return self


# --------------------------------------------------------------------------
# Gatilhos: o contrato com o modulo de sentimento
# --------------------------------------------------------------------------

class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Trigger(BaseModel):
    """A watchlist que o agente de credito emite e o modulo de sentimento
    vigia. Transforma 'leia todas as noticias do Brasil' (ilimitado) em
    'este documento fala do gatilho 4?' (fechado).

    kind=metric  -> checavel contra o proximo ITR, sem LLM.
    kind=event   -> precisa de leitura; `external_ref` ancora a busca
                    (ex.: numero do processo no TCU).
    """

    id: str
    kind: Literal["metric", "event"]
    description: str
    severity: Severity
    action_if_fired: str

    # kind=metric
    metric_key: str | None = None
    operator: Literal["<=", ">=", "<", ">"] | None = None
    threshold: float | None = None
    accounting_basis: AccountingBasis | None = None

    # kind=event
    external_ref: str | None = None          # "TC 012.715/2017-4"
    search_terms: list[str] = []             # alimenta o crawler

    @model_validator(mode="after")
    def _shape(self) -> Trigger:
        if self.kind == "metric":
            missing = [
                f for f in ("metric_key", "operator", "threshold", "accounting_basis")
                if getattr(self, f) is None
            ]
            if missing:
                raise ValueError(f"trigger metric sem {missing}")
        else:
            if not self.search_terms:
                raise ValueError("trigger event sem search_terms")
        return self


class Risk(BaseModel):
    rank: int = Field(ge=1)
    title: str
    severity: Severity
    probability: Literal["low", "medium-low", "medium", "medium-high", "high"]
    trigger_ids: list[str] = []
    mitigants: list[str] = []


class DataGap(BaseModel):
    """O que falta. `blocking=True` impede decisao definitiva sobre o titulo.

    `missing_keys` amarra a lacuna as chaves que ela desculpa. E o que impede o
    incentivo perverso: sem isso, o caminho mais barato para o verificador
    aprovar e emitir MENOS fatos, e a omissao passa em silencio. Com isso,
    omitir vira um ato explicito e auditavel -- `requirements.py` exige que
    toda chave do conjunto minimo esteja presente como Fact OU nomeada aqui.
    """

    item: str
    why_it_matters: str
    blocking: bool = False
    missing_keys: list[str] = []


# --------------------------------------------------------------------------
# Opiniao
# --------------------------------------------------------------------------

class Decision(str, Enum):
    INVEST = "invest"
    PASS = "pass"
    CONDITIONAL = "conditional"


class Confidence(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    MEDIUM_HIGH = "medium-high"
    HIGH = "high"


class SpreadRequirement(BaseModel):
    """'Que spread eu exigiria', que NAO e 'o spread atual compensa'.

    Sem preco de secundario, a segunda pergunta e inrespondivel -- e o
    esquema forca a distincao ao nao ter campo para 'compensa'.
    """

    index: Literal["CDI", "IPCA", "PRE", "SELIC"]
    tenor_years: float
    min_spread_bps: float
    max_spread_bps: float
    benchmark_note: str | None = None        # "vs NTN-B 2040"


class Opinion(BaseModel):
    decision: Decision
    conditions: list[str] = []
    implied_rating: str                      # "AAA(bra)"
    rating_scale: str = "brazilian national"
    rating_bias: Literal["positive", "stable", "at-ceiling", "negative"] | None = None
    public_rating: str | None = None
    confidence: Confidence
    required_spread: list[SpreadRequirement] = []
    thesis: str = Field(min_length=50)
    bear_case: str = Field(min_length=50)    # obrigatorio: argumente contra si

    @model_validator(mode="after")
    def _conditional_needs_conditions(self) -> Opinion:
        if self.decision is Decision.CONDITIONAL and not self.conditions:
            raise ValueError("decisao CONDITIONAL exige conditions explicitas")
        return self


class CreditOpinion(BaseModel):
    """Raiz. E isto que o agente de portfolio consome -- nao markdown."""

    schema_version: Literal["1.0"] = "1.0"
    issuer: Issuer
    as_of: date
    reference_period: str
    source_documents: list[str]

    # Em que base os indices manchete devem ser lidos. Era uma constante
    # escondida em render._metrics (REGULATORY), o que so funcionava para
    # transmissoras: numa siderurgica todo indice saia INDISPONIVEL porque o
    # codigo procurava fatos numa base que o emissor nunca publica. A escolha
    # e do analista e pertence ao objeto, nao ao renderizador.
    primary_basis: AccountingBasis = AccountingBasis.IFRS

    facts: list[Fact] = []
    reported_metrics: list[ReportedMetric] = []
    estimates: list[Estimate] = []
    instruments: list[Instrument] = []
    covenants: list[Covenant] = []
    triggers: list[Trigger] = []
    risks: list[Risk] = []
    data_gaps: list[DataGap] = []
    opinion: Opinion

    @model_validator(mode="after")
    def _integrity(self) -> CreditOpinion:
        seen: set[tuple[str, str, AccountingBasis]] = set()
        for f in self.facts:
            k = (f.key, f.period, f.accounting_basis)
            if k in seen:
                raise ValueError(f"fato duplicado: {k}")
            seen.add(k)

        seen_rm: set[tuple[str, str, AccountingBasis]] = set()
        for rm in self.reported_metrics:
            k = (rm.key, rm.period, rm.accounting_basis)
            if k in seen_rm:
                raise ValueError(f"indice reportado duplicado: {k}")
            seen_rm.add(k)

        known = {t.id for t in self.triggers}
        for r in self.risks:
            for tid in r.trigger_ids:
                if tid not in known:
                    raise ValueError(f"risco '{r.title}' aponta trigger inexistente: {tid}")

        cids = {c.id for c in self.covenants}
        for inst in self.instruments:
            for cid in inst.covenant_ids:
                if cid not in cids:
                    raise ValueError(f"instrumento {inst.code} aponta covenant inexistente: {cid}")
        return self

    # --- consultas usadas por metrics.py -------------------------------
    def fact(self, key: str, period: str, basis: AccountingBasis) -> Fact | None:
        for f in self.facts:
            if (f.key, f.period, f.accounting_basis) == (key, period, basis):
                return f
        return None

    def reported(self, key: str, period: str) -> list[ReportedMetric]:
        return [rm for rm in self.reported_metrics
                if rm.key == key and rm.period == period]
