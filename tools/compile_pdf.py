"""Compila um parecer .tex em PDF.

Ponte fina sobre o pacote `pdflatex` (que por sua vez chama o binario
pdflatex do sistema). Serve aos dois geradores de parecer do repo -- os de
credito (`credit/latex.py`) e os de portfolio (`portfolio/report.py`) --
que emitem `.tex` mas nunca PDF: nao ha toolchain LaTeX garantida na
maquina, entao a compilacao final e um passo a parte, opcional, aqui.

Uso:
    python -m tools.compile_pdf reports/KLABIN_aux/parecer-klabin-1t26.tex

Requer um binario pdflatex no PATH (TeX Live / MiKTeX) e o pacote
`pdflatex` no env `flab`. Se nao houver toolchain, os `.tex` continuam
sendo o entregavel -- compile-os onde houver LaTeX.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def compile_latex(file_name: str, keep_pdf: bool = True, keep_log: bool = True):
    """Compila `{file_name}.tex` em PDF. `file_name` vem SEM a extensao.

    Mantida a assinatura original do helper solto; retorna a tripla
    (pdf_bytes, log, completed_process) do pacote `pdflatex`.
    """
    from pdflatex import PDFLaTeX  # import tardio: so exige a dependencia ao compilar

    pdfl = PDFLaTeX.from_texfile(f"{file_name}.tex")
    return pdfl.create_pdf(keep_pdf_file=keep_pdf, keep_log_file=keep_log)


def compile_pdf(tex_path: Path) -> Path:
    """Compila `tex_path` (com ou sem a extensao .tex) e grava o PDF ao lado.

    Retorna o caminho do PDF. Levanta FileNotFoundError se o .tex nao existe.
    """
    tex_path = Path(tex_path)
    if tex_path.suffix != ".tex":
        tex_path = tex_path.with_suffix(".tex")
    if not tex_path.exists():
        raise FileNotFoundError(f"arquivo .tex nao encontrado: {tex_path}")

    stem = str(tex_path.with_suffix(""))
    pdf_bytes, _log, _proc = compile_latex(stem)

    out = tex_path.with_suffix(".pdf")
    out.write_bytes(pdf_bytes)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compila um parecer .tex em PDF.")
    ap.add_argument("tex", type=Path, help="caminho do .tex (a extensao e opcional)")
    args = ap.parse_args(argv)
    try:
        out = compile_pdf(args.tex)
    except FileNotFoundError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    except ImportError:
        print(
            "erro: pacote `pdflatex` ausente. No env flab: pip install pdflatex "
            "(e um binario pdflatex no PATH: TeX Live / MiKTeX).",
            file=sys.stderr,
        )
        return 2
    print(f"PDF gerado: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
