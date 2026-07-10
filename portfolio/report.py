"""Parecer de portfolio em LaTeX. Como o de credito, e uma PROJECAO do objeto.

Duas decisoes que valem ser ditas em voz alta.

**O renderizador reavalia.** `render_tex` chama `checks.evaluate` e ignora os
`findings` que vierem no objeto. Se confiasse neles, um agente poderia escrever
`verdict=PASS` num JSON e o parecer imprimiria. A projecao so pode afirmar o
que ela mesma acabou de calcular.

**Os numeros nao passam pela prosa do agente.** `thesis`, `bear_case` e
`rebalance` sao texto autoral e sao escapados; tudo que e quantidade vem de
`Finding.observed` e `FactorExposure.share`. Um numero redigido a mao dentro de
um paragrafo e um numero que nada confere.

Formatacao numerica e escape sao importados de `credit.latex`: um so escapador,
um so formato brasileiro. Duplica-los seria criar duas verdades sobre onde vai
a virgula.

Cada portfolio e uma PASTA autocontida (`portfolio/books/<nome>/`): mandato
(`mandato.jsonc`), posicoes (`book.py`) e o parecer que este modulo deposita ao
lado deles (`parecer-<nome>.tex`). Sem `-o`, e la que o .tex vai parar.

Nao ha toolchain LaTeX nesta maquina; gere o .tex e compile:
    pdflatex -interaction=nonstopmode parecer.tex && pdflatex parecer.tex

Uso:
    python -m portfolio.report credito            # grava na pasta do portfolio
    python -m portfolio.report transbrasil        # idem
    python -m portfolio.report vol --summary      # so o resumo no terminal
    python -m portfolio.report credito -o outro/caminho.tex
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from credit.latex import bps, brn, brpct, esc, sanity
from .checks import evaluate
from .mandate import Finding, Scope, Verdict
from .schema import PortfolioAssessment

_VERDICT_COLOR = {
    Verdict.PASS: "verdeok",
    Verdict.WARN: "amarelocond",
    Verdict.BREACH: "vermelhoruim",
    Verdict.NOT_CHECKABLE: "cinzaescuro",
}

_SCOPE_PT = {Scope.SNAPSHOT: "retrato", Scope.SERIES: "serie", Scope.JUDGMENT: "julgamento"}


# --------------------------------------------------------------------------
# Formatacao por regra: uma fracao do NAV e um bps nao se imprimem igual
# --------------------------------------------------------------------------

# Excesso de retorno tem direcao (bater ou perder do benchmark). Tracking error
# e uma dispersao: sempre positiva, e imprimir "+144 bps" sugere um sentido
# que a grandeza nao tem.
_AS_BPS = {"benchmark.excess_return"}
_AS_BPS_UNSIGNED = {"benchmark.tracking_error"}
_AS_PLAIN = {"benchmark.information_ratio"}
_AS_YEARS = {"risk.duration_band", "risk.max_spread_duration"}
_AS_RATIO = {"universe.require_hedge"}   # 1,00 = juro real neutralizado
_AS_MONEY = {"strategy.vega", "strategy.min_vega", "strategy.max_vega",
             "universe.min_position_size"}
# Grandezas com direcao: um delta de -0,5% e um de +0,5% dizem coisas opostas.
# Sem o sinal explicito, comprado e vendido se confundem na tabela.
_SIGNED = {"strategy.net_delta_band"}


def fmt(rule: str, value: float | None) -> str:
    """Sem isto, um alpha de 1008 bps sairia como '100800,0\\%'."""
    if value is None:
        return "---"
    if rule in _AS_BPS:
        return bps(value)
    if rule in _AS_BPS_UNSIGNED:
        return f"{brn(abs(value), 0)} bps"
    if rule in _AS_PLAIN:
        return brn(value, 2)
    if rule in _AS_YEARS:
        return f"{brn(value, 2)} anos"
    if rule in _AS_RATIO:
        return brn(value, 2) + "$\\times$"
    if rule in _AS_MONEY:
        return brn(value, 0)
    if rule in _SIGNED:
        sinal = "+" if value >= 0 else ""
        return sinal + brpct(value, 1)
    return brpct(value, 1)          # o resto e fracao do NAV / do bruto


def _plain(s: str) -> str:
    """`fmt` emite LaTeX (fonte unica de formato); o resumo de terminal desfaz
    os tokens que ela pode conter. Sem isto, um ratio sai como '0,00$\\times$'."""
    return s.replace(r"$\times$", "x").replace(r"\%", "%")


PREAMBLE = r"""\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[brazil]{babel}
\usepackage[margin=2.2cm]{geometry}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{array}
\usepackage{xcolor}
\usepackage{colortbl}
\usepackage{enumitem}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}

\definecolor{verdeok}{HTML}{1B7F3B}
\definecolor{vermelhoruim}{HTML}{A32020}
\definecolor{amarelocond}{HTML}{9A6700}
\definecolor{cinzaescuro}{HTML}{5A5A5A}
\definecolor{cinza}{HTML}{F2F2F2}
\definecolor{linha}{HTML}{555555}

\newcolumntype{R}{>{\raggedleft\arraybackslash}p{2.0cm}}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}

\setlength{\parindent}{0pt}
\setlength{\parskip}{0.6em}
\renewcommand{\arraystretch}{1.25}

\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\color{linha}\MANDATO}
\fancyhead[R]{\small\color{linha}\DATABASE}
\fancyfoot[C]{\small\thepage}
\renewcommand{\headrulewidth}{0.4pt}

\newcommand{\metodologia}[1]{\begin{quote}\small\itshape\color{linha}#1\end{quote}}
"""


def _cabecalho(a: PortfolioAssessment) -> list[str]:
    m = a.mandate
    L = [PREAMBLE.replace(r"\MANDATO", esc(m.name)).replace(r"\DATABASE", esc(a.as_of))]
    L.append(r"\begin{document}")
    L.append(r"\begin{center}")
    L.append(r"{\LARGE\bfseries Ader\^encia ao Mandato}\\[0.3em]")
    L.append(r"{\large " + esc(m.name) + r"}\\[0.8em]")
    L.append(r"\end{center}")

    L.append(r"\begin{center}\begin{tabular}{@{}ll@{}}\toprule")
    L.append(rf"Data-base & {esc(a.as_of)} \\")
    L.append(rf"Estrat\'egia & \texttt{{{esc(m.strategy.value)}}} \\")
    L.append(rf"Patrim\^onio l\'iquido & {brn(a.nav, 0)} {esc(m.base_currency)} \\")
    L.append(rf"Exposi\c{{c}}\~ao bruta & {brn(a.gross, 0)} "
             rf"({brpct(a.gross / a.nav, 1)} do PL) \\")
    L.append(rf"Exposi\c{{c}}\~ao l\'iquida & {brn(a.net, 0)} \\")
    if a.cash:
        L.append(rf"Caixa & {brn(a.cash, 0)} \\")
    if m.benchmark:
        L.append(rf"Benchmark & {esc(m.benchmark.id)} \\")
    L.append(r"\bottomrule\end{tabular}\end{center}")

    L.append(r"\metodologia{Caixa n\~ao entra na exposi\c{c}\~ao bruta: cont\'a-lo "
             r"inflaria a alavancagem e diluiria toda concentra\c{c}\~ao. Todo valor "
             r"deste parecer \'e recalculado por \texttt{portfolio/checks.py} a partir "
             r"das posi\c{c}\~oes; o modelo de linguagem n\~ao decide se um limite foi "
             r"violado, e n\~ao redige n\'umeros.}")
    return L


def _veredito(a: PortfolioAssessment) -> list[str]:
    c = {v: [f for f in a.findings if f.verdict is v] for v in Verdict}
    n_breach, n_unchecked = len(c[Verdict.BREACH]), len(c[Verdict.NOT_CHECKABLE])

    if n_breach:
        titulo, cor = "N\\~AO ADERENTE", "vermelhoruim"
    elif n_unchecked:
        titulo, cor = "ADERENTE NO QUE FOI POSS\\'IVEL AVALIAR", "amarelocond"
    else:
        titulo, cor = "ADERENTE", "verdeok"

    L = [r"\section*{1. Veredito}"]
    L.append(r"\begin{center}")
    L.append(rf"{{\Large\bfseries\color{{{cor}}} {titulo}}}")
    L.append(r"\end{center}")
    L.append(r"\begin{center}\begin{tabular}{@{}lr@{}}\toprule")
    for v in (Verdict.BREACH, Verdict.NOT_CHECKABLE, Verdict.WARN, Verdict.PASS):
        L.append(rf"{{\color{{{_VERDICT_COLOR[v]}}}\textbf{{{esc(v.value)}}}}} & "
                 rf"{len(c[v])} regra(s) \\")
    L.append(r"\bottomrule\end{tabular}\end{center}")

    if n_unchecked:
        L.append(rf"\textbf{{{n_unchecked} regra(s) n\~ao foram avaliadas por falta de "
                 rf"dado.}} Uma regra sem insumo n\~ao \'e uma regra cumprida. "
                 rf"Ver se\c{{c}}\~ao 5.")
    return L


def _fase1(a: PortfolioAssessment) -> list[str]:
    L = [r"\section*{2. O que a carteira tem, de fato}"]

    L.append(r"\subsection*{2a. Unidades de risco --- o que se move junto}")
    L.append(r"\begin{longtable}{@{}L{4.0cm}RRRL{5.4cm}@{}}\toprule")
    L.append(r"\textbf{Unidade} & \textbf{Bruto} & \textbf{L\'iquido} & "
             r"\textbf{\% bruto} & \textbf{Instrumentos} \\ \midrule \endhead")
    for u in a.risk_units:
        L.append(rf"{esc(u.label)} & {brn(u.gross, 0)} & {brn(u.net, 0)} & "
                 rf"{brpct(u.share, 1)} & {{\small {esc(', '.join(u.instruments))}}} \\")
    L.append(r"\bottomrule\end{longtable}")
    if any(len(u.instruments) > 1 for u in a.risk_units):
        L.append(r"\metodologia{Uma unidade com v\'arios instrumentos n\~ao \'e uma "
                 r"cesta: \'e uma posi\c{c}\~ao. Quatro op\c{c}\~oes compradas contra "
                 r"278 a\c{c}\~oes vendidas do mesmo subjacente s\~ao um trade, e o "
                 r"bruto que as soma mede o risco errado.}")

    L.append(r"\subsection*{2b. Concentra\c{c}\~ao por nome}")
    L.append(r"\begin{center}\begin{tabular}{@{}L{5.0cm}RR@{}}\toprule")
    L.append(r"\textbf{Emissor} & \textbf{Exposi\c{c}\~ao} & \textbf{\% bruto} \\ \midrule")
    from .checks import issuer_exposure
    nomes = {p.issuer_key: p.issuer_name for p in a.positions}
    for k, v in sorted(issuer_exposure(a.positions).items(), key=lambda kv: -kv[1]):
        L.append(rf"{esc(nomes.get(k, k))} & {brn(v, 0)} & {brpct(v / a.gross, 1)} \\")
    L.append(r"\bottomrule\end{tabular}\end{center}")

    L.append(r"\subsection*{2c. Concentra\c{c}\~ao por fator}")
    L.append(r"\begin{longtable}{@{}L{5.2cm}L{2.4cm}RL{5.0cm}@{}}\toprule")
    L.append(r"\textbf{Fator} & \textbf{Tipo} & \textbf{\% bruto} & "
             r"\textbf{Emissores} \\ \midrule \endhead")
    for fe in a.factor_exposures:
        L.append(rf"\texttt{{\small {esc(fe.factor_id)}}} & {{\small {esc(fe.kind)}}} & "
                 rf"{brpct(fe.share, 1)} & {{\small {esc(', '.join(fe.issuers))}}} \\")
    L.append(r"\bottomrule\end{longtable}")
    L.append(r"\metodologia{Um emissor exposto a dois fatores conta \textbf{inteiro} em "
             r"cada um. Nada \'e rateado: se o TCU decidir contra a RBSE, a posi\c{c}\~ao "
             r"inteira se move, n\~ao metade dela. Por isso as exposi\c{c}\~oes somam "
             r"mais que o livro --- s\~ao lentes sobre o mesmo capital, n\~ao fatias "
             r"dele. Fatores macro (CDI, IPCA) vêm do indexador de cada papel, nunca de "
             r"uma etiqueta no emissor.}")
    return L


def _tabela_findings(fs: list[Finding]) -> list[str]:
    L = [r"\begin{longtable}{@{}L{5.0cm}L{3.4cm}RRL{4.0cm}@{}}\toprule",
         r"\textbf{Regra} & \textbf{Sujeito} & \textbf{Observado} & \textbf{Limite} & "
         r"\textbf{Nota} \\ \midrule \endhead"]
    for f in fs:
        L.append(rf"\texttt{{\small {esc(f.rule)}}} & {{\small {esc(f.subject)}}} & "
                 rf"{fmt(f.rule, f.observed)} & {fmt(f.rule, f.limit)} & "
                 rf"{{\small {esc(f.note)}}} \\")
    L.append(r"\bottomrule\end{longtable}")
    return L


def _fase2(a: PortfolioAssessment) -> list[str]:
    L = [r"\section*{3. Confronto com o mandato}"]

    breaches = [f for f in a.findings if f.verdict is Verdict.BREACH]
    warns = [f for f in a.findings if f.verdict is Verdict.WARN]
    passes = [f for f in a.findings if f.verdict is Verdict.PASS]

    if breaches:
        L.append(r"\subsection*{3a. Viola\c{c}\~oes}")
        L += _tabela_findings(breaches)
        contribs = sorted({c for f in breaches for c in f.contributors})
        if contribs:
            L.append(rf"\textbf{{Emissores implicados:}} {esc(', '.join(contribs))}.")
    else:
        L.append(r"\subsection*{3a. Viola\c{c}\~oes}")
        L.append(r"\textit{Nenhuma. Note que isso vale apenas para as regras "
                 r"avali\'aveis --- ver se\c{c}\~ao 5.}")

    if warns:
        L.append(r"\subsection*{3b. Margem fina}")
        L += _tabela_findings(warns)

    if passes:
        L.append(r"\subsection*{3c. Regras cumpridas}")
        L += _tabela_findings(passes)
    return L


def _estrategia(a: PortfolioAssessment) -> list[str]:
    """A secao que so existe porque a estrategia virou invariante."""
    fs = [f for f in a.findings if f.rule.startswith("strategy.")]
    if not fs:
        return []
    inv = a.mandate.invariants
    L = [r"\section*{4. A estrat\'egia como invariante}"]
    L.append(rf"O mandato declara \texttt{{{esc(a.mandate.strategy.value)}}}. Isso n\~ao "
             rf"\'e um r\'otulo: \'e um conjunto de propriedades que o Python testa.")
    L.append(r"\begin{center}\begin{tabular}{@{}L{5.6cm}RRL{2.6cm}@{}}\toprule")
    L.append(r"\textbf{Invariante} & \textbf{Observado} & \textbf{Limite} & "
             r"\textbf{Veredito} \\ \midrule")
    for f in fs:
        cor = _VERDICT_COLOR[f.verdict]
        L.append(rf"\texttt{{\small {esc(f.rule)}}} & {fmt(f.rule, f.observed)} & "
                 rf"{fmt(f.rule, f.limit)} & {{\color{{{cor}}} {esc(f.verdict.value)}}} \\")
    L.append(r"\bottomrule\end{tabular}\end{center}")

    if inv.net_delta_band and inv.min_vega is not None:
        L.append(r"\metodologia{As duas invariantes s\~ao independentes. Retire o hedge "
                 r"de um book long vol e o vega segue positivo --- ele \textbf{continua} "
                 r"comprado em volatilidade --- enquanto o delta l\'iquido sai da banda "
                 r"e o book vira direcional. Um r\'otulo n\~ao distingue os dois casos; "
                 r"a aritm\'etica sim. Gregas s\'o s\~ao somadas se \textbf{toda} perna "
                 r"as informar: se uma n\~ao informa delta, o delta do livro \'e "
                 r"desconhecido, n\~ao a soma das outras.}")
    return L


def _nao_avaliaveis(a: PortfolioAssessment) -> list[str]:
    fs = [f for f in a.findings if f.verdict is Verdict.NOT_CHECKABLE]
    L = [r"\section*{5. O que n\~ao foi poss\'ivel avaliar}"]
    if not fs:
        L.append(r"\textit{Nada. Toda regra do mandato p\^ode ser confrontada com dado.}")
        return L

    L.append(r"Uma regra sem insumo \textbf{n\~ao \'e uma regra cumprida}. Aprovar por "
             r"omiss\~ao \'e o modo de falha que este pipeline existe para impedir.")
    L.append(r"\begin{longtable}{@{}L{4.8cm}L{2.6cm}L{3.0cm}L{5.0cm}@{}}\toprule")
    L.append(r"\textbf{Regra} & \textbf{Escopo} & \textbf{Falta} & \textbf{Por que importa} "
             r"\\ \midrule \endhead")
    for f in fs:
        L.append(rf"\texttt{{\small {esc(f.rule)}}} & {esc(_SCOPE_PT[f.scope])} & "
                 rf"{{\small\ttfamily {esc(', '.join(f.missing)) or '---'}}} & "
                 rf"{{\small {esc(f.note)}}} \\")
    L.append(r"\bottomrule\end{longtable}")

    faltantes = sorted({m for f in fs for m in f.missing})
    if faltantes:
        L.append(rf"\textbf{{Insumos que destravariam este parecer:}} "
                 rf"\texttt{{{esc(', '.join(faltantes))}}}.")
    return L


def _autoral(a: PortfolioAssessment) -> list[str]:
    L = [r"\section*{6. Tese}", esc(a.thesis)]
    if a.rebalance:
        L.append(r"\section*{7. Rebalanceamento}")
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.15em]")
        L.extend(rf"\item {esc(r)}" for r in a.rebalance)
        L.append(r"\end{itemize}")
        if a.mandate.universe.min_position_size:
            L.append(rf"\metodologia{{Toda sugest\~ao respeita o tamanho m\'inimo "
                     rf"negoci\'avel de {brn(a.mandate.universe.min_position_size, 0)}. "
                     rf"Uma sugest\~ao que o gestor n\~ao consegue executar n\~ao \'e "
                     rf"uma sugest\~ao.}}")
    L.append(r"\section*{8. Argumento contra a pr\'opria conclus\~ao}")
    L.append(esc(a.bear_case))
    return L


def _apendice(a: PortfolioAssessment) -> list[str]:
    L = [r"\clearpage", r"\section*{Ap\^endice A --- Posi\c{c}\~oes}"]
    L.append(r"\begin{longtable}{@{}L{3.2cm}L{1.2cm}RL{1.2cm}RL{2.0cm}L{1.6cm}@{}}\toprule")
    L.append(r"\textbf{Instrumento} & \textbf{Tipo} & \textbf{Valor} & \textbf{\'Indice} & "
             r"\textbf{Dur.} & \textbf{Rating} & \textbf{12.431} \\ \midrule \endhead")
    for p in a.positions:
        inc = {True: "sim", False: "n\\~ao", None: r"\textbf{?}"}[p.incentivada_12431]
        # Swap na escritura: contratual->efetivo, como no parecer de credito.
        idx = (rf"{esc(p.index)}$\to${esc(p.swap_to_index)}" if p.swap_to_index
               else (esc(p.index) if p.index else "---"))
        # `None` e duration desconhecida (---); `0,0` e um floater com duration
        # de taxa nula (Klabin pos-swap). Distinguir 0.0 de None importa: sao
        # fatos diferentes, e `if p.duration_years` colapsaria os dois.
        dur = brn(p.duration_years, 1) if p.duration_years is not None else "---"
        L.append(rf"{{\small {esc(p.instrument_code or p.issuer_name)}}} & {esc(p.sec_type)} & "
                 rf"{brn(p.market_value, 0)} & {{\small {idx}}} & {dur} & "
                 rf"{{\small {esc(p.rating) if p.rating else '---'}}} & {inc} \\")
    L.append(r"\bottomrule\end{longtable}")

    L.append(r"\section*{Ap\^endice B --- Etiquetagem de fatores}")
    L.append(r"O \'unico ponto do parecer onde entra julgamento do analista. Os "
             r"identificadores v\^em de um registro fechado (\texttt{portfolio/factors.py}); "
             r"um id inventado \'e recusado.")
    nomes = {p.issuer_key: p.issuer_name for p in a.positions}
    for tag in a.issuer_factors:
        L.append(rf"\textbf{{{esc(nomes.get(tag.issuer_key, tag.issuer_key))}}} "
                 rf"(\texttt{{\small {esc(tag.issuer_key)}}})")
        L.append(rf"\texttt{{\small {esc(', '.join(tag.factor_ids))}}}")
        L.append(esc(tag.rationale))
    L.append(r"\metodologia{A etiqueta \'e a entrada que sustenta tudo: a aritm\'etica "
             r"a jusante s\'o vale o que ela vale. Se uma viola\c{c}\~ao depende de uma "
             r"etiqueta incerta, diga qual, e diga que remov\^e-la derruba a "
             r"exposi\c{c}\~ao abaixo do limite.}")
    return L


def render_tex(a: PortfolioAssessment) -> str:
    """Reavalia SEMPRE. Os `findings` que vierem no objeto sao ignorados."""
    a = evaluate(a)
    L: list[str] = []
    L += _cabecalho(a)
    L += _veredito(a)
    L += _fase1(a)
    L += _fase2(a)
    L += _estrategia(a)
    L += _nao_avaliaveis(a)
    L += _autoral(a)
    L += _apendice(a)
    L.append(r"\end{document}")
    return "\n\n".join(L) + "\n"


def summary(a: PortfolioAssessment) -> str:
    """Resumo de terminal. Mesma fonte, sem LaTeX."""
    a = evaluate(a)
    out = [f"{a.mandate.name}  ({a.as_of})",
           f"  PL {a.nav:,.0f} {a.mandate.base_currency} | bruto {a.gross:,.0f} "
           f"| liquido {a.net:,.0f} | caixa {a.cash:,.0f}", ""]
    out.append("  unidades de risco")
    for u in a.risk_units:
        out.append(f"    {u.label:<14}{u.gross:>14,.0f} bruto  {u.net:>14,.0f} liquido"
                   f"   {', '.join(u.instruments)}")
    out.append("")
    for v in (Verdict.BREACH, Verdict.NOT_CHECKABLE, Verdict.WARN):
        fs = [f for f in a.findings if f.verdict is v]
        if not fs:
            continue
        out.append(f"  {v.value.upper()} ({len(fs)})")
        for f in fs:
            obs = "-" if f.observed is None else _plain(fmt(f.rule, f.observed))
            lim = "-" if f.limit is None else _plain(fmt(f.rule, f.limit))
            out.append(f"    {f.rule:<38}{f.subject:<22}{obs:>12} / {lim}")
            if f.note:
                out.append(f"      {f.note}")
        out.append("")
    n = sum(1 for f in a.findings if f.verdict is Verdict.PASS)
    out.append(f"  cumpre: {n} regra(s)")
    return "\n".join(out)


_BOOKS = {
    "credito": "portfolio.books.credito_cdi.book",
    "transbrasil": "portfolio.books.transbrasil.book",
    "vol": "portfolio.books.vol_spcx.book",
}


def main() -> int:
    ap = argparse.ArgumentParser(prog="portfolio.report")
    ap.add_argument("case", choices=sorted(_BOOKS), help="book a avaliar")
    ap.add_argument("-o", "--out", type=Path, help="grava o .tex")
    ap.add_argument("--summary", action="store_true", help="resumo no terminal")
    ap.add_argument("--no-hedge", action="store_true",
                    help="book de vol sem o delta hedge (demonstra a invariante)")
    args = ap.parse_args()

    import importlib
    mod = importlib.import_module(_BOOKS[args.case])
    a = mod.build(hedged=not args.no_hedge) if args.case == "vol" else mod.build()

    sys.stdout.reconfigure(encoding="utf-8")
    print(summary(a))
    if args.summary:
        return 0

    # O parecer mora na PASTA DO PROPRIO PORTFOLIO, ao lado do mandato: cada
    # portfolio e uma pasta autocontida (mandato + book + parecer). Sem `-o`, e
    # la que o relatorio e depositado -- nome derivado do caso.
    out = args.out or (Path(mod.__file__).parent / f"parecer-{args.case}.tex")
    tex = render_tex(a)
    problems = sanity(tex)
    for p in problems:
        print(f"AVISO: {p}", file=sys.stderr)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tex, encoding="utf-8")
    print(f"\nescrito em {out}  ({len(tex):,} bytes)")
    print(f"compile com:  pdflatex -interaction=nonstopmode {out.name} && "
          f"pdflatex {out.name}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
