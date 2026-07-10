"""Espaco de trabalho por emissor: {EMISSOR}_aux, e a triagem dos documentos.

Existe por dois motivos, um de arrumacao e um de economia.

Arrumacao: cada analise deixava restos soltos em reports/ (taesa_table.txt,
relatorio-isa.md, ...). Agora tudo que nao e documento-fonte mora em
reports/{EMISSOR}_aux/, e a pasta e descartavel.

Economia, que e o motivo de verdade. O ITR da CSN tem 117 paginas. Um agente
que abre PDF as cegas gasta o contexto inteiro antes de formar uma opiniao, e
o que ele mais precisa saber e trivial de computar sem LLM nenhum: em que
pagina aparece cada rotulo de credito. `triage` responde isso varrendo o texto
com o MESMO lexico que o verificador usa depois. O agente le o indice, decide
quais paginas importam, e so entao gasta tokens.

Uso:
    python -m credit.workspace CSN                 # docs em reports/CSN
    python -m credit.workspace CSN --docs caminho/ --root reports
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .verify import LABELS, _ascii

# Termos que nao sao rotulos de fato, mas decidem a leitura: onde estao os
# covenants, o cronograma de amortizacao, as debentures, os avais.
STRUCTURE_TERMS: dict[str, list[str]] = {
    "covenants": [r"\bcovenant", r"clausula restritiva", r"vencimento antecipado",
                  r"indice financeiro"],
    "debentures": [r"debentur"],
    "cronograma": [r"cronograma de amortizacao", r"amortizacao de divida",
                   r"vencimentos"],
    "garantias": [r"\baval\b", r"fianca", r"alienacao fiduciaria", r"garantia real"],
    "12.431": [r"12\.?431", r"incentivada"],
    "swaps": [r"\bswap", r"hedge accounting", r"derivativ"],
    "partes_relacionadas": [r"partes relacionadas"],
}

PAGE_MARK = re.compile(r"^===== \[p\.(\d+)\] =====$", re.M)


def aux_dir(issuer: str, root: Path = Path("reports")) -> Path:
    return root / f"{issuer.upper()}_aux"


def pdf_to_pages(pdf: Path) -> list[str]:
    """-table preserva colunas. Sem isso, um numero de tabela fica a 26
    caracteres do proprio rotulo e a 21 do rotulo da linha de baixo."""
    r = subprocess.run(["pdftotext", "-table", "-enc", "UTF-8", str(pdf), "-"],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"pdftotext falhou em {pdf.name}: {r.stderr[:200]!r}")
    return r.stdout.decode("utf-8", "replace").split("\f")


def dump_text(pdf: Path, out_dir: Path) -> Path:
    """Texto paginado e grepavel. O agente usa Grep aqui, nao no PDF."""
    pages = pdf_to_pages(pdf)
    out = out_dir / f"{pdf.stem}.txt"
    body = "".join(f"===== [p.{i}] =====\n{p}\n" for i, p in enumerate(pages, 1))
    out.write_text(body, encoding="utf-8")
    return out


@dataclass(frozen=True)
class DocProfile:
    name: str
    pages: int
    image_pages: list[int]        # sem texto: DRE/balanco escaneado
    hits: dict[str, list[int]]    # termo -> paginas


def _printed_label(page: str) -> str | None:
    """A pagina impressa costuma diferir da pagina do PDF (capa sem texto,
    'PAGINA: 69 de 115'). O verificador calibra o offset sozinho, mas ver o
    descasamento no indice evita que o agente cite a pagina errada de proposito."""
    m = re.search(r"P[AÁ]GINA:\s*(\d+)\s*de\s*\d+", page, re.I)
    return m.group(1) if m else None


def profile(pdf: Path) -> DocProfile:
    pages = pdf_to_pages(pdf)
    terms = {k: v for k, v in LABELS.items()}
    terms.update(STRUCTURE_TERMS)

    hits: dict[str, list[int]] = {}
    image_pages: list[int] = []
    for i, raw in enumerate(pages, 1):
        if len(raw.strip()) < 40:
            image_pages.append(i)
            continue
        low = _ascii(raw).lower()
        for key, pats in terms.items():
            if any(re.search(p, low, re.M) for p in pats):
                hits.setdefault(key, []).append(i)
    return DocProfile(pdf.name, len(pages), image_pages, hits)


def _fmt_pages(ps: list[int], cap: int = 12) -> str:
    if not ps:
        return "—"
    shown = ", ".join(str(p) for p in ps[:cap])
    return shown + (f" … (+{len(ps) - cap})" if len(ps) > cap else "")


def triage(issuer: str, docs: Path, root: Path = Path("reports")) -> Path:
    aux = aux_dir(issuer, root)
    text_dir = aux / "text"
    text_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(docs.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"nenhum PDF em {docs}")

    profiles = []
    for pdf in pdfs:
        dump_text(pdf, text_dir)
        profiles.append(profile(pdf))

    L = [f"# Triagem — {issuer.upper()}\n",
         f"Documentos em `{docs}`. Texto paginado em `{text_dir}` "
         f"(marcadores `===== [p.N] =====`, N = página do PDF).\n",
         "Use `Grep` sobre os `.txt`. Só abra o PDF se o texto sair corrompido.\n",
         "## Documentos\n",
         "| Documento | Páginas | Sem texto (imagem) |", "|---|---|---|"]
    for p in profiles:
        L.append(f"| `{p.name}` | {p.pages} | {_fmt_pages(p.image_pages)} |")

    fact_keys = [k for k in LABELS]
    L.append("\n## Onde cada rótulo de fato aparece\n")
    L.append("Mesmo léxico que `credit/verify.py` usa para conferir. "
             "Se um rótulo não aparece em nenhuma página, o fato não existe "
             "como texto — é `DataGap`, não estimativa disfarçada.\n")
    for p in profiles:
        L.append(f"\n**`{p.name}`**\n")
        L.append("| Rótulo | Páginas (PDF) |")
        L.append("|---|---|")
        for k in fact_keys:
            if k in p.hits:
                L.append(f"| `{k}` | {_fmt_pages(p.hits[k])} |")
        ausentes = [k for k in fact_keys if k not in p.hits]
        if ausentes:
            L.append(f"| *ausentes* | {', '.join(f'`{a}`' for a in ausentes)} |")

    L.append("\n## Estrutura da dívida\n")
    for p in profiles:
        rows = [(t, p.hits[t]) for t in STRUCTURE_TERMS if t in p.hits]
        if not rows:
            continue
        L.append(f"\n**`{p.name}`**\n")
        L.append("| Tema | Páginas (PDF) |")
        L.append("|---|---|")
        for t, ps in rows:
            L.append(f"| {t} | {_fmt_pages(ps)} |")

    L.append("\n## Avisos\n")
    for p in profiles:
        if p.image_pages:
            L.append(f"- `{p.name}`: {len(p.image_pages)} página(s) sem texto "
                     f"({_fmt_pages(p.image_pages)}). Todo número que só existe "
                     f"aí é `DataGap` — o verificador não o encontrará.")
    L.append("- Página impressa ≠ página do PDF. O verificador calibra o offset "
             "pela mediana dos acertos; cite a página **impressa no documento**, "
             "de forma consistente.")
    L.append("- Escalas diferem entre fontes: o ITR publica em **milhares**, o "
             "release em **milhões**. Declare `scale` em cada `Fact`; "
             "`metrics.py` normaliza, mas só se você disser a verdade.\n")

    idx = aux / "index.md"
    idx.write_text("\n".join(L), encoding="utf-8")
    return idx


def main() -> int:
    ap = argparse.ArgumentParser(prog="credit.workspace")
    ap.add_argument("issuer", help="CSN, ISA, TAESA …")
    ap.add_argument("--docs", type=Path, help="pasta dos PDFs (default reports/<ISSUER>)")
    ap.add_argument("--root", type=Path, default=Path("reports"))
    a = ap.parse_args()
    docs = a.docs or (a.root / a.issuer.upper())
    idx = triage(a.issuer, docs, a.root)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"triagem escrita em {idx}")
    print(f"texto paginado em  {aux_dir(a.issuer, a.root) / 'text'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
