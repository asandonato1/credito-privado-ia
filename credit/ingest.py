"""Porta de entrada do pipeline: valida e VERIFICA um CreditOpinion em JSON.

E isto que o agente de credito chama. O laco e:

    agente escreve JSON  ->  python -m credit.ingest ...  ->  exit != 0
                                       ^                          |
                                       +---- agente corrige ------+

O agente nao "declara" que conferiu. Ele so termina quando o processo sai com
codigo zero. Se inventar um numero, sai NAO ENCONTRADO. Se pendurar no rotulo
errado, sai 'rotulo alheio' com o nome do dono verdadeiro.

Uso:
    python -m credit.ingest credit/cases/foo.json --pdf release.pdf
    python -m credit.ingest --print-schema > creditopinion.schema.json
    python -m credit.ingest --dump-example credit/cases/isa_1t26.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .requirements import (
    REQUIRED_KEYS,
    Coverage,
    assert_lexicon_covers_required,
    check_coverage,
)
from .schema import CreditOpinion
from .verify import LabelVerdict, UnresolvedDocument, Verdict, verify_multi

# Vereditos que reprovam a ingestao. ABSENT e NO_LEXICON apenas avisam:
# significam "nao pude julgar", nao "esta errado".
FAILING_NUMBER = {Verdict.NOT_FOUND, Verdict.WRONG_PAGE, Verdict.AMBIGUOUS}
FAILING_LABEL = {LabelVerdict.MISMATCH, LabelVerdict.SIGN_MISMATCH}
WARNING_LABEL = {LabelVerdict.ABSENT, LabelVerdict.NO_LEXICON}


def load(path: Path) -> CreditOpinion:
    return CreditOpinion.model_validate_json(path.read_text(encoding="utf-8"))


def run(json_path: Path, pdf_paths: list[Path]) -> int:
    try:
        assert_lexicon_covers_required()
    except RuntimeError as exc:
        print(f"CONFIGURACAO INVALIDA: {exc}", file=sys.stderr)
        return 4

    try:
        op = load(json_path)
    except ValidationError as exc:
        print(f"ESQUEMA INVALIDO ({exc.error_count()} erro(s)):\n", file=sys.stderr)
        for e in exc.errors():
            loc = ".".join(str(p) for p in e["loc"])
            print(f"  {loc}: {e['msg']}", file=sys.stderr)
        return 2

    print(f"esquema ok. emissor={op.issuer.legal_name} periodo={op.reference_period}")
    print(f"fatos={len(op.facts)} indices reportados={len(op.reported_metrics)} "
          f"estimativas={len(op.estimates)} gatilhos={len(op.triggers)} "
          f"lacunas={len(op.data_gaps)}\n")

    # Cobertura ANTES da verificacao: nao adianta conferir fatos impecaveis se
    # os fatos que decidem a alavancagem simplesmente nao foram emitidos.
    print("cobertura do conjunto minimo\n")
    coverage = check_coverage(op)
    for c in coverage:
        print(c)
    uncovered = [c for c in coverage if c.fails]
    stale = [c for c in coverage if c.status is Coverage.STALE_GAP]
    print()

    try:
        checks, offsets = verify_multi(op, pdf_paths)
    except UnresolvedDocument as exc:
        print(f"PROCEDENCIA IRRESOLVIVEL: {exc}", file=sys.stderr)
        return 2
    desc = "  ".join(f"{n} ({o:+d})" for n, o in offsets.items())
    print(f"verificacao contra {desc}\n")

    fails, warns = [], []
    for c in checks:
        print(c)
        # Chave do conjunto minimo sem padrao no lexico passaria SEM verificacao
        # de rotulo -- e a rede teria um furo exatamente onde mais importa.
        unchecked_required = (
            c.label.verdict is LabelVerdict.NO_LEXICON and c.fact.key in REQUIRED_KEYS
        )
        if (c.verdict in FAILING_NUMBER or c.label.verdict in FAILING_LABEL
                or unchecked_required):
            fails.append(c)
        elif c.label.verdict in WARNING_LABEL:
            warns.append(c)

    print(f"\n{len(checks) - len(fails) - len(warns)} ok, "
          f"{len(warns)} aviso(s), {len(fails)} falha(s)")

    for c in warns:
        print(f"  aviso  {c.fact.key}@{c.fact.period}: {c.label} "
              f"-- nao foi possivel julgar o rotulo")
    for c in stale:
        print(f"  aviso  {c.key}: {c.note}")

    if uncovered:
        print("\nCONJUNTO MINIMO INCOMPLETO:", file=sys.stderr)
        for c in uncovered:
            print(f"  {c.key}@{c.period}: ausente e sem DataGap que o nomeie. "
                  f"Destrava: {c.unlocks}.", file=sys.stderr)
        print("  Emita o Fact, ou registre um DataGap com o key em `missing_keys` "
              "explicando por que o documento nao o traz.", file=sys.stderr)
        print("  Omitir e permitido. Omitir em silencio, nao.", file=sys.stderr)
        return 3

    if fails:
        print("\nCORRIJA E RODE DE NOVO:", file=sys.stderr)
        for c in fails:
            f = c.fact
            if c.verdict is Verdict.NOT_FOUND:
                print(f"  {f.key}@{f.period}={f.value}: nao existe no documento. "
                      f"Ou o numero esta errado, ou o fato deveria ser uma "
                      f"Estimate, ou um DataGap.", file=sys.stderr)
            elif c.verdict is Verdict.WRONG_PAGE:
                print(f"  {f.key}@{f.period}={f.value}: nao esta na p.{f.provenance.page}. "
                      f"Esta em {c.found_pages}.", file=sys.stderr)
            elif c.verdict is Verdict.AMBIGUOUS:
                print(f"  {f.key}@{f.period}={f.value}: aparece em {len(c.found_pages)} "
                      f"paginas; cite a pagina onde ele e DEFINIDO.", file=sys.stderr)
            elif c.label.verdict is LabelVerdict.SIGN_MISMATCH:
                print(f"  {f.key}@{f.period}={f.value}: o rotulo na p.{f.provenance.page} "
                      f"diz o CONTRARIO do sinal. Um 'Prejuizo Liquido de R$ 555,0' e "
                      f"value=-555.0. Corrija o sinal, nao o rotulo.", file=sys.stderr)
            elif c.label.verdict is LabelVerdict.NO_LEXICON:
                print(f"  {f.key}@{f.period}: chave do conjunto minimo sem padrao de "
                      f"rotulo em verify.LABELS. Cadastre o rotulo, ou use uma das "
                      f"chaves canonicas -- caso contrario o fato entra sem verificacao.",
                      file=sys.stderr)
            else:
                print(f"  {f.key}@{f.period}={f.value}: na p.{f.provenance.page} este "
                      f"numero pertence a '{c.label.nearest_key}', nao a '{f.key}'.",
                      file=sys.stderr)
        return 1

    print("\nOK: todo fato existe na pagina citada e sob o rotulo declarado.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="credit.ingest")
    ap.add_argument("json", nargs="?", type=Path)
    # Repetivel: --pdf release.pdf --pdf itr.pdf. Com mais de um, cada fato e
    # conferido contra o arquivo nomeado no seu provenance.document.
    ap.add_argument("--pdf", type=Path, action="append", default=[],
                    help="documento-fonte (repita para varios)")
    ap.add_argument("--print-schema", action="store_true")
    ap.add_argument("--dump-example", type=Path, metavar="OUT")
    args = ap.parse_args()

    if args.print_schema:
        print(json.dumps(CreditOpinion.model_json_schema(), indent=2, ensure_ascii=False))
        return 0

    if args.dump_example:
        from .cases.isa_energia_1t26 import build
        args.dump_example.parent.mkdir(parents=True, exist_ok=True)
        args.dump_example.write_text(
            json.dumps(build().model_dump(mode="json"), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"exemplo escrito em {args.dump_example}")
        return 0

    if not args.json or not args.pdf:
        ap.error("informe o JSON e ao menos um --pdf")
    for p in args.pdf:
        if not p.exists():
            ap.error(f"documento inexistente: {p}")
    return run(args.json, args.pdf)


if __name__ == "__main__":
    raise SystemExit(main())
