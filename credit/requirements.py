"""Conjunto minimo de fatos, e a exigencia de justificar cada ausencia.

Motivacao, de um erro real. O verificador so pune INCLUSAO: se voce afirma um
numero, ele confere. Nao pune OMISSAO. Rodando o agente na TAESA, ele fez a
conta certa e o comportamento errado:

    "calculei a mao que os rotulos vizinhos venceriam, seria MISMATCH
     garantido, entao omiti de proposito em vez de gastar uma rodada."

O caminho mais barato para sair com exit 0 era emitir menos fatos. Metade dos
indices saiu INDISPONIVEL, e a analise ficou pior por causa do mecanismo que
deveria torna-la mais confiavel.

A correcao e simetrica: para cada chave do conjunto minimo, ou existe um `Fact`,
ou existe um `DataGap` que a NOMEIA em `missing_keys`. Omitir continua sendo
permitido -- e o release da TAESA de fato traz a DRE como imagem -- mas passa a
ser um ato explicito, com justificativa, que um revisor consegue auditar.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal

from .schema import CreditOpinion

PeriodKind = Literal["as_of", "quarter", "ltm"]


@dataclass(frozen=True)
class RequiredFact:
    key: str
    period_kind: PeriodKind
    unlocks: str          # o indice que esta chave torna calculavel


# Cada linha existe porque destrava um indice. Nao ha item decorativo.
REQUIRED: list[RequiredFact] = [
    RequiredFact("net_debt", "as_of", "DL/EBITDA, DL/(DL+PL)"),
    RequiredFact("gross_debt", "as_of", "DB/EBITDA, divida CP / divida bruta"),
    RequiredFact("cash", "as_of", "caixa / divida de curto prazo"),
    RequiredFact("short_term_debt", "as_of", "caixa / divida CP, muro de vencimentos"),
    RequiredFact("equity", "as_of", "DL/(DL+PL)"),
    RequiredFact("ebitda", "quarter", "cobertura de juros"),
    RequiredFact("ebitda", "ltm", "DL/EBITDA -- o indice central de alavancagem"),
    RequiredFact("revenue", "quarter", "margem EBITDA, trajetoria"),
    RequiredFact("net_financial_expense", "quarter", "EBITDA / desp. financeira liquida"),
    RequiredFact("interest_expense", "quarter", "cobertura de caixa (ex-variacao monetaria)"),
]

REQUIRED_KEYS: frozenset[str] = frozenset(rf.key for rf in REQUIRED)


def assert_lexicon_covers_required() -> None:
    """Toda chave obrigatoria precisa de rotulo em verify.LABELS.

    Sem rotulo, `label_check` devolve NO_LEXICON e o fato entra SEM verificacao
    semantica -- justamente na chave que decide a alavancagem. E um erro de
    manutencao (alguem acrescenta um RequiredFact e esquece o rotulo), entao
    falha na largada, alto e claro, e nao em silencio numa analise.
    """
    from .verify import LABELS   # import tardio: verify importa schema, nao isto

    missing = sorted(REQUIRED_KEYS - set(LABELS))
    if missing:
        raise RuntimeError(
            f"chaves obrigatorias sem padrao de rotulo em verify.LABELS: {missing}. "
            f"Cadastre o rotulo ou remova a chave de REQUIRED."
        )

# Chave sintetica: nao e um Fact, e um atributo de Instrument. Exigida porque
# a isencao de IR (Lei 12.431) muda o retorno liquido e, portanto, o spread
# exigido. "Nao sei" e resposta legitima; silencio nao e.
INSTRUMENT_REQUIRED = "incentivada_12431"


class Coverage(str, Enum):
    PRESENT = "PRESENTE"
    GAPPED = "AUSENTE (justificada)"
    MISSING = "AUSENTE SEM JUSTIFICATIVA"
    STALE_GAP = "LACUNA OBSOLETA"   # gap nomeia chave que, afinal, existe


@dataclass(frozen=True)
class CoverageCheck:
    key: str
    period: str
    status: Coverage
    unlocks: str = ""
    note: str = ""

    @property
    def fails(self) -> bool:
        return self.status is Coverage.MISSING

    def __str__(self) -> str:
        head = f"  {self.status.value:<28} {self.key}@{self.period}"
        if self.status is Coverage.MISSING:
            return f"{head}  destrava: {self.unlocks}"
        return f"{head}  {self.note}"


def resolve_period(kind: PeriodKind, reference_period: str) -> str:
    if kind == "ltm":
        return f"LTM_{reference_period}"
    return reference_period  # 'as_of' e 'quarter' usam o proprio trimestre


def _gap_naming(op: CreditOpinion, key: str, period: str | None = None) -> str | None:
    """Aceita 'ebitda' ou a forma qualificada 'ebitda@LTM_1T26'.

    A forma qualificada e a correta quando a mesma chave existe em periodos
    diferentes: uma lacuna sobre o EBITDA de 12 meses nao deve desculpar a
    ausencia do EBITDA trimestral.
    """
    wanted = {key} | ({f"{key}@{period}"} if period else set())
    for g in op.data_gaps:
        if wanted & set(g.missing_keys):
            return g.item
    return None


def check_coverage(op: CreditOpinion) -> list[CoverageCheck]:
    out: list[CoverageCheck] = []
    present = {(f.key, f.period) for f in op.facts}

    for rf in REQUIRED:
        period = resolve_period(rf.period_kind, op.reference_period)
        has_fact = (rf.key, period) in present
        gap = _gap_naming(op, rf.key, period)

        if has_fact and gap:
            out.append(CoverageCheck(rf.key, period, Coverage.STALE_GAP, rf.unlocks,
                                     f"o fato existe; remova de missing_keys de '{gap}'"))
        elif has_fact:
            out.append(CoverageCheck(rf.key, period, Coverage.PRESENT, rf.unlocks))
        elif gap:
            out.append(CoverageCheck(rf.key, period, Coverage.GAPPED, rf.unlocks,
                                     f"justificada por: {gap}"))
        else:
            out.append(CoverageCheck(rf.key, period, Coverage.MISSING, rf.unlocks))

    # Instrumentos: enquadramento na Lei 12.431 precisa ser conhecido ou
    # explicitamente declarado desconhecido.
    unknown = [i for i in op.instruments if i.incentivada_12431 is None]
    if unknown:
        gap = _gap_naming(op, INSTRUMENT_REQUIRED)
        ids = ", ".join(i.code or f"{i.issue_number}a" for i in unknown)
        status = Coverage.GAPPED if gap else Coverage.MISSING
        out.append(CoverageCheck(
            INSTRUMENT_REQUIRED, f"{len(unknown)} instrumento(s)", status,
            "spread exigido depende da isencao de IR para PF",
            f"justificada por: {gap}" if gap else f"sem justificativa: {ids}"))

    return out
