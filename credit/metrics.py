"""Aritmetica de credito. Deterministica, auditavel, fora do LLM.

Cada funcao devolve um MetricResult que ou traz o valor COM a formula e os
fatos que a alimentaram, ou traz o motivo de nao existir. Nunca um numero
sem procedencia, nunca um numero silenciosamente estimado.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .schema import AccountingBasis, CreditOpinion, Fact


@dataclass(frozen=True)
class MetricResult:
    name: str
    value: float | None
    formula: str | None = None
    inputs: list[str] = field(default_factory=list)   # "key@period[basis] p.NN"
    unavailable_reason: str | None = None
    basis: AccountingBasis | None = None
    period: str | None = None
    derived: bool = False      # alguma perna foi derivada, nao lida

    @property
    def ok(self) -> bool:
        return self.value is not None

    def key_period(self) -> str:
        return f"{self.period}[{self.basis.value if self.basis else '?'}]"

    def __str__(self) -> str:
        if not self.ok:
            return f"{self.name:<34} INDISPONIVEL -- {self.unavailable_reason}"
        mark = " *" if self.derived else ""
        return f"{self.name:<34} {self.value:>10,.3f}{mark}   [{self.formula}]"


def _cite(f: Fact) -> str:
    return f"{f.key}@{f.period}[{f.accounting_basis.value}] p.{f.provenance.page}"


# O ITR da CVM publica em MILHARES; o release publica em MILHOES. Uma analise
# de credito seria le os dois: o EBITDA sai do release, o patrimonio liquido
# sai do balanco. Antes desta normalizacao, `debt_to_capital` somava 40.505,0
# (mm) com 26.000.000 (mil) e devolvia um numero plausivel e absurdo, sem
# levantar excecao nenhuma.
_SCALE_TO_MM: dict[str, float] = {"units": 1e-6, "thousands": 1e-3, "millions": 1.0}


def _mm(f: Fact) -> float:
    """Valor do fato em milhoes da sua moeda."""
    return f.value * _SCALE_TO_MM[f.scale]


def _currency_clash(*facts: Fact) -> str | None:
    """Escala se converte; moeda, nao. Somar BRL com USD e outro tipo de erro."""
    moedas = {f.currency for f in facts}
    if len(moedas) > 1:
        return f"moedas divergentes: {sorted(moedas)}"
    return None


@dataclass(frozen=True)
class Quantity:
    """Um valor em milhoes, com sua procedencia, lido OU derivado."""
    value_mm: float
    cite: str
    derived: bool = False


def _qty(op: CreditOpinion, key: str, period: str, basis: AccountingBasis) -> Quantity | None:
    """Resolve uma grandeza: o fato publicado, ou a derivacao aritmetica dele.

    A CSN nao publica divida liquida em base IFRS -- publica em base gerencial.
    Mas publica divida bruta e caixa, ambos IFRS, ambos verificados. A subtracao
    e aritmetica sobre fatos conferidos, entao pertence ao Python, exatamente
    como um quociente. Sem isto, TODO indice da CSN saia INDISPONIVEL: a perna
    de cima estava numa base e a de baixo noutra, e o pipeline -- corretamente
    -- se recusava a dividir.

    ATENCAO ao que a derivacao NAO e. `divida bruta - caixa` ignora aplicacoes
    financeiras de longo prazo, derivativos de protecao da divida e a divida em
    substancia que nao mora na linha de emprestimos (risco sacado, pre-pagamento
    de commodity). E um piso da divida liquida, nao a medida do emissor. Por
    isso `derived=True` viaja junto e aparece no parecer.
    """
    f = op.fact(key, period, basis)
    if f is not None:
        return Quantity(_mm(f), _cite(f))

    if key != "net_debt":
        return None

    gross = op.fact("gross_debt", period, basis)
    cash = op.fact("cash", period, basis)
    if gross is None or cash is None or _currency_clash(gross, cash):
        return None
    return Quantity(_mm(gross) - _mm(cash),
                    f"DERIVADO: {_cite(gross)} - {_cite(cash)}", derived=True)


def _ratio(
    op: CreditOpinion,
    name: str,
    num_key: str,
    den_key: str,
    period_num: str,
    period_den: str,
    basis: AccountingBasis,
) -> MetricResult:
    """Numerador e denominador na MESMA base contabil. Nao negociavel.

    A ISA publica seis EBITDAs. Dividir divida liquida consolidada por EBITDA
    gerencial (que soma o EBITDA proporcional das JVs) infla a cobertura e
    subestima a alavancagem. O erro nao levanta excecao em lugar nenhum --
    so aqui.
    """
    num = _qty(op, num_key, period_num, basis)
    den = _qty(op, den_key, period_den, basis)

    missing = []
    if num is None:
        missing.append(f"{num_key}@{period_num}[{basis.value}]")
    if den is None:
        missing.append(f"{den_key}@{period_den}[{basis.value}]")
    if missing:
        est = [e.key for e in op.estimates if e.key in (num_key, den_key)]
        hint = f" (ha ESTIMATIVA para {est}, nao usada)" if est else ""
        return MetricResult(name, None, basis=basis, period=period_num,
                            unavailable_reason=f"fato ausente: {', '.join(missing)}{hint}")

    n, d = num.value_mm, den.value_mm
    if d == 0:
        return MetricResult(name, None, basis=basis, period=period_num,
                            unavailable_reason="denominador zero")
    return MetricResult(
        name=name,
        value=n / d,
        formula=f"{n:,.1f} / {d:,.1f}  [R$ mm]",
        inputs=[num.cite, den.cite],
        basis=basis,
        period=period_num,
        derived=num.derived or den.derived,
    )


# --- alavancagem -----------------------------------------------------------

def net_debt_to_ebitda(op: CreditOpinion, basis: AccountingBasis,
                       stock_period: str, ltm_period: str) -> MetricResult:
    """Estoque (divida numa data) sobre fluxo (EBITDA em 12 meses). Os dois
    periodos sao distintos e a assinatura obriga a declarar ambos."""
    return _ratio(op, f"DL/EBITDA [{basis.value}]", "net_debt", "ebitda",
                  stock_period, ltm_period, basis)


def gross_debt_to_ebitda(op: CreditOpinion, basis: AccountingBasis,
                         stock_period: str, ltm_period: str) -> MetricResult:
    return _ratio(op, f"DB/EBITDA [{basis.value}]", "gross_debt", "ebitda",
                  stock_period, ltm_period, basis)


def debt_to_capital(op: CreditOpinion, basis: AccountingBasis, period: str) -> MetricResult:
    """Unica metrica que SOMA dois fatos. Por isso e a unica onde uma escala
    divergente nao se cancela: um quociente sobrevive a milhares/milhoes,
    uma soma nao."""
    nd = _qty(op, "net_debt", period, basis)
    eq = _qty(op, "equity", period, basis)
    if nd is None or eq is None:
        return MetricResult("DL/(DL+PL)", None, basis=basis, period=period,
                            unavailable_reason="net_debt ou equity ausente")
    n, e = nd.value_mm, eq.value_mm
    denom = n + e
    if denom == 0:
        return MetricResult("DL/(DL+PL)", None, basis=basis, period=period,
                            unavailable_reason="DL + PL = 0")
    return MetricResult("DL/(DL+PL)", n / denom,
                        f"{n:,.1f} / ({n:,.1f} + {e:,.1f})  [R$ mm]",
                        [nd.cite, eq.cite], basis=basis, period=period,
                        derived=nd.derived or eq.derived)


# --- cobertura -------------------------------------------------------------

def interest_coverage(op: CreditOpinion, basis: AccountingBasis, period: str) -> MetricResult:
    """EBITDA / despesa financeira liquida. Inclui variacao monetaria."""
    return _ratio(op, "EBITDA/desp.fin.liquida", "ebitda", "net_financial_expense",
                  period, period, basis)


def cash_interest_coverage(op: CreditOpinion, basis: AccountingBasis, period: str) -> MetricResult:
    """EBITDA / juros e encargos, EX-variacao monetaria.

    Para um emissor com 66% da divida em IPCA e receita (RAP) indexada a IPCA,
    a variacao monetaria e custo economico real mas nao-caixa no periodo, e e
    compensada pela correcao da propria receita. Esta e a leitura fiel da
    capacidade de servico da divida.
    """
    return _ratio(op, "EBITDA/juros (ex-var.monetaria)", "ebitda", "interest_expense",
                  period, period, basis)


# --- liquidez --------------------------------------------------------------

def cash_to_short_term_debt(op: CreditOpinion, basis: AccountingBasis, period: str) -> MetricResult:
    return _ratio(op, "caixa/divida curto prazo", "cash", "short_term_debt",
                  period, period, basis)


def short_term_debt_share(op: CreditOpinion, basis: AccountingBasis, period: str) -> MetricResult:
    return _ratio(op, "divida CP / divida bruta", "short_term_debt", "gross_debt",
                  period, period, basis)


# --- covenants -------------------------------------------------------------

_OPS = {"<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b,
        "<": lambda a, b: a < b, ">": lambda a, b: a > b}


@dataclass(frozen=True)
class CovenantCheck:
    covenant_id: str
    creditor: str
    metric: str
    observed: float | None
    threshold: float | None
    operator: str
    passes: bool | None            # None = indecidivel (metrica ou limiar ausente)
    declared_status: str
    note: str = ""

    @property
    def undisclosed(self) -> bool:
        return self.threshold is None

    def __str__(self) -> str:
        if self.threshold is None:
            obs = f"{self.observed:,.3f}" if self.observed is not None else "?"
            return (f"  {self.covenant_id:<22} {obs:>7} {self.operator} ??? "
                    f"-> LIMIAR NAO DIVULGADO (declarado: {self.declared_status})")
        if self.observed is None:
            return f"  {self.covenant_id:<22} INDISPONIVEL ({self.note})"
        verdict = "OK" if self.passes else "DESCUMPRIDO"
        return (f"  {self.covenant_id:<22} {self.observed:>7,.3f} {self.operator} "
                f"{self.threshold:<6,.2f} -> {verdict:<12} "
                f"(declarado: {self.declared_status}) {self.note}")


def check_covenants(op: CreditOpinion, computed: dict[str, MetricResult]) -> list[CovenantCheck]:
    """Confronta o limiar contratual com a metrica que NOS calculamos.

    Se o emissor declara COMPLIANT e a nossa conta diz DESCUMPRIDO, isso e o
    achado. Se declara WAIVED, confirmamos que a quebra e real.
    """
    out = []
    for cov in op.covenants:
        res = computed.get(cov.metric_key)
        if res is None or not res.ok:
            reason = res.unavailable_reason if res else "metrica nao calculada"
            out.append(CovenantCheck(cov.id, cov.creditor, cov.metric_key, None,
                                     cov.threshold, cov.operator, None,
                                     cov.status.value, reason))
            continue
        # Limiar nao divulgado: sabemos onde estamos, nao sabemos onde e a
        # parede. Reportar o observado sem veredito -- e o que o documento
        # permite afirmar, e nada alem disso.
        if cov.threshold is None:
            out.append(CovenantCheck(cov.id, cov.creditor, cov.metric_key, res.value,
                                     None, cov.operator, None, cov.status.value,
                                     cov.threshold_note or "limiar nao divulgado"))
            continue
        passes = _OPS[cov.operator](res.value, cov.threshold)
        note = ""
        if not passes and cov.status.value == "compliant":
            note = "<-- emissor declara conformidade; nossa conta discorda"
        if not passes and cov.debt_scope_mm:
            note = note or f"divida sujeita: R$ {cov.debt_scope_mm:,.1f} mm"
        out.append(CovenantCheck(cov.id, cov.creditor, cov.metric_key, res.value,
                                 cov.threshold, cov.operator, passes,
                                 cov.status.value, note))
    return out


# --- reconciliacao: o que o emissor diz x o que os componentes dizem -------

class Recon(str, Enum):
    AGREE = "CONFERE"
    DIVERGE = "DIVERGE"
    BASIS_MISMATCH = "BASE DIFERENTE"   # reportado noutra base; nao comparavel
    NOT_COMPUTED = "SEM CONTRAPARTE"    # nao conseguimos calcular


@dataclass(frozen=True)
class Reconciliation:
    key: str
    period: str
    status: Recon
    reported: float
    computed: float | None = None
    tolerance: float | None = None
    note: str = ""
    page: int | None = None

    def __str__(self) -> str:
        head = f"  {self.status.value:<16} {self.key}@{self.period}"
        if self.computed is None:
            return f"{head}  emissor={self.reported:,.3f} (p.{self.page})  {self.note}"
        delta = self.computed - self.reported
        return (f"{head}  emissor={self.reported:,.3f} (p.{self.page})  "
                f"nosso={self.computed:,.3f}  delta={delta:+,.3f}  {self.note}")


def reconcile(op: CreditOpinion, computed: dict[str, MetricResult]) -> list[Reconciliation]:
    """Confronta cada indice publicado pelo emissor com o nosso calculo.

    E a mesma logica de `check_covenants`, aplicada aos indices de manchete.
    Divergencia alem do arredondamento e onde se pega uma companhia
    redefinindo EBITDA a seu favor -- a pergunta que nenhum resumo faz.

    Concordancia dentro da tolerancia de arredondamento nao e trivialidade:
    prova que os componentes que extraimos SAO os que o emissor usou, o que
    valida a extracao inteira de uma vez.
    """
    out: list[Reconciliation] = []
    for rm in op.reported_metrics:
        res = computed.get(rm.key)
        page = rm.provenance.page

        if res is None:
            out.append(Reconciliation(rm.key, rm.period, Recon.NOT_COMPUTED, rm.value,
                                      note="metrica nao esta no conjunto calculado",
                                      page=page))
            continue

        if res.period is not None and res.period != rm.period:
            out.append(Reconciliation(
                rm.key, rm.period, Recon.NOT_COMPUTED, rm.value, page=page,
                note=f"so calculamos {res.key_period()}"))
            continue

        if res.basis is not None and res.basis != rm.accounting_basis:
            note = rm.definition_note or "sem nota de definicao do emissor"
            out.append(Reconciliation(
                rm.key, rm.period, Recon.BASIS_MISMATCH, rm.value, page=page,
                note=f"emissor usa [{rm.accounting_basis.value}], calculamos em "
                     f"[{res.basis.value}]. {note}"))
            continue

        if not res.ok:
            out.append(Reconciliation(rm.key, rm.period, Recon.NOT_COMPUTED, rm.value,
                                      note=res.unavailable_reason or "", page=page))
            continue

        # Tolerancia derivada das casas decimais publicadas: 3,72 publicado
        # comporta qualquer valor em [3,715 ; 3,725).
        tol = 0.5 * 10 ** (-rm.decimals)
        agree = abs(res.value - rm.value) <= tol
        out.append(Reconciliation(
            rm.key, rm.period, Recon.AGREE if agree else Recon.DIVERGE,
            rm.value, res.value, tol, page=page,
            note="dentro do arredondamento" if agree
                 else f"fora da tolerancia de +/-{tol:g}: INVESTIGAR a definicao do emissor"))
    return out


def resolve_basis(op: CreditOpinion, legs: list[tuple[str, str]],
                  preferred: list[AccountingBasis]) -> AccountingBasis | None:
    """Escolhe UMA base em que todas as pernas existam. Nunca mistura.

    Impor `primary_basis` a todas as metricas e forte demais. A CSN publica
    divida liquida e EBITDA em base gerencial, e balanco em IFRS: exigir a base
    gerencial em DL/(DL+PL) deixa a metrica indisponivel, embora as duas pernas
    existam, verificadas, em IFRS.

    A invariante que importa continua intacta -- numerador e denominador na
    MESMA base. O que se relaxa e a pretensao de que uma unica base sirva ao
    documento inteiro. A base escolhida viaja no MetricResult e aparece no
    parecer, entao a escolha nunca e silenciosa.
    """
    ordem = list(dict.fromkeys([*preferred, *AccountingBasis]))
    for b in ordem:
        if all(_qty(op, k, p, b) is not None for k, p in legs):
            return b
    return None


# Pernas de cada indice: (chave, tipo_de_periodo). 'stock' usa a data-base,
# 'ltm' os ultimos 12 meses. E daqui que sai a busca de base compativel.
_LEGS: dict[str, list[tuple[str, str]]] = {
    "net_debt_to_ebitda":   [("net_debt", "stock"), ("ebitda", "ltm")],
    "gross_debt_to_ebitda": [("gross_debt", "stock"), ("ebitda", "ltm")],
    "debt_to_capital":      [("net_debt", "stock"), ("equity", "stock")],
    "interest_coverage":    [("ebitda", "stock"), ("net_financial_expense", "stock")],
    "cash_interest_coverage": [("ebitda", "stock"), ("interest_expense", "stock")],
    "cash_to_st_debt":      [("cash", "stock"), ("short_term_debt", "stock")],
    "st_debt_share":        [("short_term_debt", "stock"), ("gross_debt", "stock")],
}

_FUNCS = {
    "net_debt_to_ebitda": lambda op, b, s, l: net_debt_to_ebitda(op, b, s, l),
    "gross_debt_to_ebitda": lambda op, b, s, l: gross_debt_to_ebitda(op, b, s, l),
    "debt_to_capital": lambda op, b, s, l: debt_to_capital(op, b, s),
    "interest_coverage": lambda op, b, s, l: interest_coverage(op, b, s),
    "cash_interest_coverage": lambda op, b, s, l: cash_interest_coverage(op, b, s),
    "cash_to_st_debt": lambda op, b, s, l: cash_to_short_term_debt(op, b, s),
    "st_debt_share": lambda op, b, s, l: short_term_debt_share(op, b, s),
}


def covenant_basis_for(op: CreditOpinion, metric_key: str) -> AccountingBasis | None:
    """Se um covenant testa a metrica, ela se mede na base DAQUELE covenant --
    o credor acelera com a formula da escritura, nao com a nossa."""
    for cov in op.covenants:
        if cov.metric_key == metric_key:
            return cov.accounting_basis
    return None


def compute_all(op: CreditOpinion) -> dict[str, MetricResult]:
    """Todos os indices, cada um na melhor base disponivel. Fonte unica para
    render.py e latex.py."""
    stock, ltm = op.reference_period, f"LTM_{op.reference_period}"
    out: dict[str, MetricResult] = {}
    for name, legs in _LEGS.items():
        resolved = [(k, stock if kind == "stock" else ltm) for k, kind in legs]
        preferred = [b for b in (covenant_basis_for(op, name), op.primary_basis) if b]
        basis = resolve_basis(op, resolved, preferred) or op.primary_basis
        out[name] = _FUNCS[name](op, basis, stock, ltm)
    return out


def headroom_to_covenant(op: CreditOpinion, covenant_id: str,
                         computed: dict[str, MetricResult],
                         stock_period: str = "1T26",
                         ltm_period: str = "LTM_1T26") -> str:
    """Quanto de EBITDA falta para reenquadrar. Responde 'e recuperavel?'"""
    cov = next((c for c in op.covenants if c.id == covenant_id), None)
    if cov is None:
        return f"covenant {covenant_id} inexistente"
    res = computed.get(cov.metric_key)
    if res is None or not res.ok:
        return f"{covenant_id}: metrica indisponivel"
    if cov.threshold is None:
        return (f"{covenant_id}: observado {res.value:.2f}x, mas o limiar nao e "
                f"divulgado -- folga incalculavel. {cov.threshold_note or ''}".strip())
    if _OPS[cov.operator](res.value, cov.threshold):
        return f"{covenant_id}: dentro do limite, folga de {abs(res.value - cov.threshold):.2f}x"

    nd = _qty(op, "net_debt", stock_period, cov.accounting_basis)
    eb = _qty(op, "ebitda", ltm_period, cov.accounting_basis)
    if nd is None or eb is None:
        return f"{covenant_id}: DESCUMPRIDO, headroom nao computavel"
    n, e = nd.value_mm, eb.value_mm
    if e == 0:
        return f"{covenant_id}: DESCUMPRIDO, headroom nao computavel (EBITDA zero)"
    needed = n / cov.threshold
    gap = (needed / e - 1) * 100
    return (f"{covenant_id}: DESCUMPRIDO. Para voltar a {cov.threshold:.1f}x seria "
            f"preciso EBITDA de R$ {needed:,.0f} mm vs. {e:,.0f} mm atuais "
            f"(+{gap:.0f}%), ou reduzir divida equivalente.")
