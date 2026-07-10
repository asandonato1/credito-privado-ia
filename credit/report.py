"""Renderiza uma CreditOpinion: valida, calcula os indices, testa covenants.

O LLM nunca ve este arquivo. Ele so produz o objeto; a aritmetica e aqui.

Uso:  python -m credit.report
"""

from . import metrics as M
from .cases.isa_energia_1t26 import build
from .schema import AccountingBasis as AB


def main() -> None:
    op = build()  # pydantic valida na construcao
    print(f"emissor : {op.issuer.legal_name}")
    print(f"cnpj    : {op.issuer.cnpj or 'NAO CONFIRMADO (data gap)'}")
    print(f"aliases : {', '.join(op.issuer.aliases)}")
    print(f"tickers : {', '.join(op.issuer.tickers)}")
    print(f"periodo : {op.reference_period}   fatos: {len(op.facts)}   "
          f"estimativas: {len(op.estimates)}")

    print("\n--- indices calculados em Python, a partir de fatos citados ---")
    computed = {
        "net_debt_to_ebitda": M.net_debt_to_ebitda(op, AB.MANAGERIAL_COVENANT, "1T26", "LTM_1T26"),
        "debt_to_capital": M.debt_to_capital(op, AB.MANAGERIAL_COVENANT, "1T26"),
        "interest_coverage": M.interest_coverage(op, AB.REGULATORY, "1T26"),
        "cash_interest_coverage": M.cash_interest_coverage(op, AB.REGULATORY, "1T26"),
        "cash_to_st_debt": M.cash_to_short_term_debt(op, AB.REGULATORY, "1T26"),
        "st_debt_share": M.short_term_debt_share(op, AB.REGULATORY, "1T26"),
    }
    for res in computed.values():
        print(f"  {res}")

    print("\n--- o que o esquema RECUSA a calcular ---")
    consol = M.net_debt_to_ebitda(op, AB.REGULATORY, "1T26", "LTM_1T26")
    print(f"  {consol}")

    print("\n--- reconciliacao: indice do emissor x nossa conta ---")
    recs = M.reconcile(op, computed)
    if not recs:
        print("  (nenhum indice reportado registrado)")
    for r in recs:
        print(r)

    print("\n--- covenants: limiar contratual x nossa conta ---")
    for chk in M.check_covenants(op, computed):
        print(chk)

    print("\n--- headroom ---")
    print(f"  {M.headroom_to_covenant(op, 'bndes_leverage', computed)}")

    print(f"\n--- watchlist para o modulo de sentimento ({len(op.triggers)}) ---")
    for t in op.triggers:
        if t.kind == "metric":
            print(f"  [{t.id}] metric   {t.metric_key} {t.operator} {t.threshold} "
                  f"[{t.accounting_basis.value}]  ({t.severity.value})")
        else:
            ref = f" ref={t.external_ref}" if t.external_ref else ""
            print(f"  [{t.id}] event    {t.description[:52]}{ref}  ({t.severity.value})")
            print(f"       termos: {', '.join(t.search_terms[:3])}")

    print("\n--- lacunas bloqueantes ---")
    for g in op.data_gaps:
        if g.blocking:
            print(f"  ! {g.item}")

    print(f"\n--- decisao: {op.opinion.decision.value.upper()} "
          f"({op.opinion.implied_rating}, vies {op.opinion.rating_bias}) ---")
    for c in op.opinion.conditions:
        print(f"  - {c}")
    print("\n  spread exigido:")
    for s in op.opinion.required_spread:
        b = f"  {s.benchmark_note}" if s.benchmark_note else ""
        print(f"    {s.index} {s.tenor_years:g}a: "
              f"{s.min_spread_bps:+.0f} a {s.max_spread_bps:+.0f} bps{b}")


if __name__ == "__main__":
    main()
