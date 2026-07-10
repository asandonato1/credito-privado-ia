"""Markdown a partir do CreditOpinion. O relatorio e uma PROJECAO do objeto.

Inverte a relacao original: antes o markdown era a fonte e o objeto uma
transcricao manual. Agora o objeto e a fonte, e a prosa e derivada -- com os
indices calculados aqui, nunca copiados do modelo.

Uso:  python -m credit.render credit/cases/isa_1t26.json > relatorio.md
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import metrics as M
from . import tax as T
from .schema import AccountingBasis as AB
from .schema import CreditOpinion, Decision


# A escolha de base vive em metrics.py: e aritmetica, nao apresentacao.
_basis_for = M.covenant_basis_for
_metrics = M.compute_all


_DECISION_PT = {
    Decision.INVEST: "INVESTIR",
    Decision.PASS: "PASSAR",
    Decision.CONDITIONAL: "CONDICIONAL",
}


def render(op: CreditOpinion) -> str:
    computed = _metrics(op)
    o = op.opinion
    L: list[str] = []

    L.append(f"# {op.issuer.legal_name} — Análise de Crédito ({op.reference_period})\n")
    L.append(f"> Fontes: {'; '.join(op.source_documents)}  ")
    L.append(f"> Data-base: {op.as_of}  ·  CNPJ: {op.issuer.cnpj or '**não confirmado**'}  ")
    L.append(f"> Também conhecida como: {', '.join(op.issuer.aliases) or '—'}  ")
    L.append(f"> Tickers: {', '.join(op.issuer.tickers) or '—'}\n")
    L.append("*Índices calculados por `credit/metrics.py` a partir de fatos verificados "
             "contra o documento. O modelo não computa quocientes.*\n")

    L.append("## 1. Recomendação\n")
    L.append(f"| Campo | Veredito |\n|---|---|")
    L.append(f"| **Decisão** | **{_DECISION_PT[o.decision]}** |")
    L.append(f"| **Rating implícito** | {o.implied_rating} ({o.rating_scale})"
             f"{f', viés {o.rating_bias}' if o.rating_bias else ''} |")
    if o.public_rating:
        L.append(f"| Rating público | {o.public_rating} |")
    L.append(f"| Confiança | {o.confidence.value} |\n")

    if o.conditions:
        L.append("**Condições:**\n")
        L.extend(f"- {c}" for c in o.conditions)
        L.append("")

    L.append("## 2. Tese\n")
    L.append(f"{o.thesis}\n")

    L.append("## 3. Índices\n")
    L.append("| Métrica | Valor | Base | Conta |\n|---|---|---|---|")
    for r in computed.values():
        if r.ok:
            b = r.basis.value if r.basis else "—"
            L.append(f"| {r.name}{'&nbsp;†' if r.derived else ''} | {r.value:,.3f} "
                     f"| `{b}` | `{r.formula}` |")
        else:
            L.append(f"| {r.name} | — | — | *{r.unavailable_reason}* |")
    L.append("")
    if any(r.derived for r in computed.values()):
        L.append("† Uma das pernas foi **derivada**, não lida: dívida líquida = dívida bruta "
                 "− caixa, sobre fatos verificados na mesma base. Não é a dívida líquida "
                 "gerencial do emissor — ignora aplicações de longo prazo, derivativos "
                 "atrelados à dívida e dívida em substância fora da linha de empréstimos "
                 "(risco sacado, pré-pagamento de commodity). É um **piso**.\n")
        for r in computed.values():
            if r.derived:
                L.append(f"- `{r.name}`: {r.inputs[0]}")
        L.append("")

    if op.estimates:
        L.append("**Estimativas registradas, não usadas em nenhum cálculo:**\n")
        for e in op.estimates:
            L.append(f"- `{e.key}@{e.period}` entre {e.low:,.1f} e {e.high:,.1f} "
                     f"({e.accounting_basis.value}). {e.derivation} "
                     f"*Não reportado porque: {e.why_not_reported}.*")
        L.append("")

    recs = M.reconcile(op, computed)
    if recs:
        L.append("## 3b. Reconciliação — o índice do emissor contra a nossa conta\n")
        L.append("| Índice | Emissor | Nosso | Δ | Veredito |\n|---|---|---|---|---|")
        for r in recs:
            nosso = f"{r.computed:,.3f}" if r.computed is not None else "—"
            delta = f"{r.computed - r.reported:+,.3f}" if r.computed is not None else "—"
            L.append(f"| `{r.key}`@{r.period} (p.{r.page}) | {r.reported:,.3f} | "
                     f"{nosso} | {delta} | **{r.status.value}** |")
        L.append("")
        for r in recs:
            if r.note:
                L.append(f"- `{r.key}`: {r.note}")
        L.append("\n*Concordância dentro do arredondamento prova que os componentes "
                 "extraídos são os mesmos que o emissor usou — valida a extração inteira. "
                 "Divergência além disso é onde se pega uma companhia redefinindo EBITDA.*\n")

    L.append("## 4. Instrumentos\n")
    L.append("| Código | Emissão | Montante | Indexador | Taxa | vs. benchmark | 12.431 | Garantia |"
             "\n|---|---|---|---|---|---|---|---|")
    for i in op.instruments:
        em = f"{i.issue_number}ª" + (f" s{i.series}" if i.series else "") if i.issue_number else "—"
        # Emissao caracterizada so pela economia: o label vira o identificador.
        cod = i.code or (i.label if i.label else None) or "—"
        amt = f"R$ {i.amount_mm:,.0f} mm" if i.amount_mm else "—"
        # Swap na escritura: o indexador contratual e o efetivo, ambos a vista.
        idx = f"{i.index}→{i.swap_to_index}" if i.swap_to_index else (i.index or "—")
        sp = f"{i.spread_bps:+.0f} bps" if i.spread_bps is not None else "—"
        bm = (f"{i.benchmark_spread_bps:+.0f} bps vs {i.benchmark}"
              if i.benchmark_spread_bps is not None else "—")
        inc = {True: "sim", False: "não", None: "**não estabelecido**"}[i.incentivada_12431]
        L.append(f"| {cod} | {em} | {amt} | {idx} | {sp} | {bm} "
                 f"| {inc} | {i.guarantee.value} |")
    L.append("")

    exempt = [i for i in op.instruments
              if i.incentivada_12431 and i.index == "IPCA"
              and i.spread_bps is not None and i.benchmark_spread_bps is not None]
    if exempt:
        L.append("## 4b. Equivalência tributária das incentivadas (PF)\n")
        L.append("O IR incide sobre o retorno **nominal**, que inclui a correção do IPCA — "
                 "não sobre a taxa real. O *gross-up* ingênuo (`real / (1 − IR)`) subestima "
                 "a isenta, e o erro cresce com a inflação.\n")
        for i in exempt:
            er = i.spread_bps / 1e4
            br = er - i.benchmark_spread_bps / 1e4
            em = i.code or f"{i.issue_number}ª emissão"
            L.append(f"**{em}** — IPCA+{er:.2%}, {i.benchmark_spread_bps:+.0f} bps vs "
                     f"{i.benchmark} (⇒ benchmark a {br:.2%} real bruto)\n")
            L.append("| Inflação | Benchmark líq. (PF, 15%) | Ganho da isenta | Conta ingênua diria | "
                     "Benchmark p/ empatar |\n|---|---|---|---|---|")
            for infl in (0.03, 0.045, 0.06):
                c = T.compare(er, br, infl, ir=0.15)
                L.append(f"| {infl:.1%} | {c.benchmark_net_real:.2%} | "
                         f"**{c.pickup_bps:+.0f} bps** | {c.naive_pickup_bps:+.0f} bps | "
                         f"{c.breakeven_benchmark_real:.2%} |")
            L.append("")
        L.append("*Spread negativo contra o soberano é normal numa isenta para pessoa "
                 "física. Para PJ a alíquota reduzida de 15% estreita muito a vantagem — "
                 "confirmar com assessoria tributária.*\n")

    L.append("## 5. Covenants — limiar contratual contra a nossa conta\n")
    L.append("| Covenant | Credor | Observado | Limite | Veredito | Declarado |\n|---|---|---|---|---|---|")
    for chk in M.check_covenants(op, computed):
        obs = f"{chk.observed:,.3f}" if chk.observed is not None else "—"
        lim = (f"{chk.operator} {chk.threshold:,.2f}" if chk.threshold is not None
               else f"{chk.operator} **não divulgado**")
        if chk.undisclosed:
            verd = "*indecidível*"
        elif chk.passes is None:
            verd = "—"
        else:
            verd = "cumpre" if chk.passes else "**DESCUMPRIDO**"
        L.append(f"| {chk.covenant_id} | {chk.creditor} | {obs} | "
                 f"{lim} | {verd} | {chk.declared_status} |")
    L.append("")
    if any(c.undisclosed for c in M.check_covenants(op, computed)):
        L.append("*Um covenant reconhecido e não quantificado não é um covenant ausente. "
                 "A distância até a parede é desconhecida, não infinita.*\n")
    for cov in op.covenants:
        hr = M.headroom_to_covenant(op, cov.id, computed,
                                    op.reference_period, f"LTM_{op.reference_period}")
        if "DESCUMPRIDO" in hr:
            L.append(f"**Headroom.** {hr}\n")

    L.append("## 6. Riscos\n")
    for r in sorted(op.risks, key=lambda x: x.rank):
        L.append(f"**{r.rank}. {r.title}** — severidade {r.severity.value}, "
                 f"probabilidade {r.probability}. Gatilhos: {', '.join(r.trigger_ids) or '—'}.")
        for m in r.mitigants:
            L.append(f"   - *Mitigante:* {m}")
        L.append("")

    L.append("## 7. Prêmio exigido\n")
    if o.required_spread:
        for s in o.required_spread:
            b = f" ({s.benchmark_note})" if s.benchmark_note else ""
            L.append(f"- **{s.index}, {s.tenor_years:g} anos:** "
                     f"{s.min_spread_bps:+.0f} a {s.max_spread_bps:+.0f} bps{b}")
    else:
        L.append("- não computado")
    L.append("\n*Isto é o spread que se exigiria para o risco medido. Não é uma "
             "afirmação de que o spread praticado compensa — sem preço de secundário, "
             "essa segunda pergunta não tem resposta.*\n")

    L.append("## 8. Monitores\n")
    L.append("| ID | Tipo | Condição | Severidade | Ação |\n|---|---|---|---|---|")
    for t in op.triggers:
        if t.kind == "metric":
            cond = (f"`{t.metric_key} {t.operator} {t.threshold}` "
                    f"[{t.accounting_basis.value}]")
        else:
            cond = t.description + (f" (ref. {t.external_ref})" if t.external_ref else "")
        L.append(f"| {t.id} | {t.kind} | {cond} | {t.severity.value} | {t.action_if_fired} |")
    L.append("")

    blocking = [g for g in op.data_gaps if g.blocking]
    if blocking:
        L.append("## 9. Lacunas bloqueantes\n")
        for g in blocking:
            L.append(f"- **{g.item}** — {g.why_it_matters}")
        L.append("")

    L.append("## 10. Argumento contra a própria conclusão\n")
    L.append(f"{o.bear_case}\n")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser(prog="credit.render")
    ap.add_argument("json", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="grava em arquivo (UTF-8)")
    args = ap.parse_args()
    op = CreditOpinion.model_validate_json(args.json.read_text(encoding="utf-8"))
    md = render(op)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
        print(f"escrito em {args.out}")
        return
    # No Windows o stdout sai em cp1252 e mutila acentos ao redirecionar.
    sys.stdout.reconfigure(encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
