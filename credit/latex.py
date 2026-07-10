"""Parecer em LaTeX. Como o markdown, e uma PROJECAO do CreditOpinion.

A escolha de projetar, em vez de deixar o agente redigir o .tex, nao e sobre
tokens -- e sobre a invariante do pipeline. Todo numero deste documento vem de
um `Fact` verificado contra a pagina do PDF, ou de uma funcao de `metrics.py`
que so consome fatos verificados. Se o agente escrevesse LaTeX, poderia digitar
"alavancagem de 3,1x" no meio de um paragrafo, e nenhuma das travas construidas
ate aqui perceberia. O modelo escreve JSON e prosa; os numeros sao do Python.

Custo em tokens para o agente: zero. Ele roda um comando.

Compilar (o toolchain nao existe nesta maquina; o .tex e autocontido):
    pdflatex -interaction=nonstopmode parecer.tex && pdflatex parecer.tex

Uso:
    python -m credit.latex credit/cases/csn_1t26.json -o reports/CSN_aux/parecer.tex
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import metrics as M
from . import tax as T
from .render import _basis_for, _metrics
from .schema import CreditOpinion, Decision

# --------------------------------------------------------------------------
# Escape e formatacao
# --------------------------------------------------------------------------

# A contrabarra vem primeiro: escapar '&' antes de '\' produziria '\textbackslash&'.
_ESC = [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"),
        ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
        ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")]


def esc(s: object) -> str:
    """Prosa autoral entra no .tex. Um '&' num nome de credor quebraria a tabela;
    um '_' num metric_key quebraria a compilacao inteira."""
    out = str(s)
    for a, b in _ESC:
        out = out.replace(a, b)
    return out


def brn(x: float | None, dec: int = 1, dash: str = "---") -> str:
    """Numero no padrao brasileiro: 40.505,0 -- nao 40,505.0.

    Troca SIMULTANEA de ',' e '.'. Encadear .replace() faz a segunda chamada
    reprocessar o resultado da primeira e devolver lixo.
    """
    if x is None:
        return dash
    return f"{x:,.{dec}f}".translate(str.maketrans(",.", ".,"))


def brpct(x: float | None, dec: int = 2) -> str:
    return "---" if x is None else f"{brn(x * 100, dec)}\\%"


def bps(x: float | None, dec: int = 0) -> str:
    if x is None:
        return "---"
    return f"{x:+,.{dec}f}".translate(str.maketrans(",.", ".,")) + " bps"


_DECISION_PT = {Decision.INVEST: "INVESTIR", Decision.PASS: "PASSAR",
                Decision.CONDITIONAL: "CONDICIONAL"}
_DECISION_COLOR = {Decision.INVEST: "verdeok", Decision.PASS: "vermelhoruim",
                   Decision.CONDITIONAL: "amarelocond"}


PREAMBLE = r"""\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[brazil]{babel}
\usepackage[margin=2.3cm]{geometry}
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
\definecolor{cinza}{HTML}{F2F2F2}
\definecolor{linha}{HTML}{555555}

\newcolumntype{R}{>{\raggedleft\arraybackslash}p{2.1cm}}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}

\setlength{\parindent}{0pt}
\setlength{\parskip}{0.6em}
\renewcommand{\arraystretch}{1.25}

\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\color{linha}\ISSUERSHORT\ --- An\'alise de Cr\'edito}
\fancyhead[R]{\small\color{linha}\PERIODO}
\fancyfoot[C]{\small\thepage}
\renewcommand{\headrulewidth}{0.4pt}

% Nota de rodape sem marcador, para o aviso metodologico.
\newcommand{\metodologia}[1]{\begin{quote}\small\itshape\color{linha}#1\end{quote}}
"""


def _header(op: CreditOpinion) -> list[str]:
    o = op.opinion
    short = op.issuer.tickers[0] if op.issuer.tickers else op.issuer.legal_name.split()[0]
    L = [PREAMBLE.replace(r"\ISSUERSHORT", esc(short)).replace(r"\PERIODO", esc(op.reference_period))]
    L.append(r"\begin{document}")
    L.append(r"\begin{center}")
    L.append(r"{\LARGE\bfseries " + esc(op.issuer.legal_name) + r"}\\[0.3em]")
    L.append(r"{\large An\'alise de Cr\'edito --- " + esc(op.reference_period) + r"}\\[0.8em]")
    L.append(r"\end{center}")

    L.append(r"\begin{center}")
    L.append(r"\begin{tabular}{@{}ll@{}}")
    L.append(r"\toprule")
    L.append(rf"Data-base & {esc(op.as_of)} \\")
    L.append(rf"CNPJ & {esc(op.issuer.cnpj) if op.issuer.cnpj else r'\textbf{n\~ao confirmado}'} \\")
    L.append(rf"Setor & {esc(op.issuer.sector)} \\")
    if op.issuer.tickers:
        L.append(rf"Tickers & {esc(', '.join(op.issuer.tickers))} \\")
    L.append(rf"Base cont\'abil prim\'aria & \texttt{{{esc(op.primary_basis.value)}}} \\")
    L.append(r"\bottomrule")
    L.append(r"\end{tabular}")
    L.append(r"\end{center}")

    L.append(r"\metodologia{Fontes: " + esc("; ".join(op.source_documents)) +
             r". Todo n\'umero deste parecer provem de um fato verificado contra a "
             r"p\'agina citada do documento-fonte, ou de um \'indice calculado por "
             r"\texttt{credit/metrics.py} a partir desses fatos. O modelo de linguagem "
             r"n\~ao computa quocientes e n\~ao redige n\'umeros.}")
    return L


def _recomendacao(op: CreditOpinion) -> list[str]:
    o = op.opinion
    cor = _DECISION_COLOR[o.decision]
    L = [r"\section*{1. Recomenda\c{c}\~ao}", r"\addcontentsline{toc}{section}{Recomenda\c{c}\~ao}"]
    L.append(r"\begin{center}")
    L.append(r"\begin{tabular}{@{}>{\columncolor{cinza}}L{4.2cm}L{9.5cm}@{}}")
    L.append(r"\toprule")
    L.append(rf"\textbf{{Decis\~ao}} & {{\bfseries\color{{{cor}}} {_DECISION_PT[o.decision]}}} \\")
    bias = f", vi\\'es {esc(o.rating_bias)}" if o.rating_bias else ""
    L.append(rf"\textbf{{Rating impl\'icito}} & {esc(o.implied_rating)} "
             rf"({esc(o.rating_scale)}){bias} \\")
    if o.public_rating:
        L.append(rf"\textbf{{Rating p\'ublico}} & {esc(o.public_rating)} \\")
    L.append(rf"\textbf{{Confian\c{{c}}a}} & {esc(o.confidence.value)} \\")
    L.append(r"\bottomrule")
    L.append(r"\end{tabular}")
    L.append(r"\end{center}")

    if o.conditions:
        L.append(r"\textbf{Condi\c{c}\~oes:}")
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.15em]")
        L.extend(rf"\item {esc(c)}" for c in o.conditions)
        L.append(r"\end{itemize}")
    return L


def _indices(op: CreditOpinion, computed: dict[str, M.MetricResult]) -> list[str]:
    L = [r"\section*{3. \'Indices}"]
    L.append(r"\begin{longtable}{@{}L{4.8cm}RL{2.9cm}L{5.2cm}@{}}")
    L.append(r"\toprule \textbf{M\'etrica} & \textbf{Valor} & \textbf{Base} & "
             r"\textbf{Conta} \\ \midrule")
    L.append(r"\endhead")
    for r in computed.values():
        if r.ok:
            dag = r"$^\dagger$" if r.derived else ""
            base = esc(r.basis.value) if r.basis else "---"
            L.append(rf"{esc(r.name)}{dag} & {brn(r.value, 3)} & "
                     rf"{{\small\ttfamily {base}}} & {{\ttfamily\small {esc(r.formula)}}} \\")
        else:
            L.append(rf"{esc(r.name)} & --- & --- & "
                     rf"\textit{{\small {esc(r.unavailable_reason)}}} \\")
    L.append(r"\bottomrule\end{longtable}")

    if any(r.derived for r in computed.values()):
        L.append(r"$^\dagger$ Uma das pernas foi \textbf{derivada}, n\~ao lida: d\'ivida "
                 r"l\'iquida $=$ d\'ivida bruta $-$ caixa, sobre fatos verificados na "
                 r"mesma base. N\~ao \'e a d\'ivida l\'iquida gerencial do emissor: "
                 r"ignora aplica\c{c}\~oes de longo prazo, derivativos atrelados \`a "
                 r"d\'ivida e d\'ivida em subst\^ancia fora da linha de empr\'estimos "
                 r"(risco sacado, pr\'e-pagamento de commodity). \'E um \textbf{piso}.")
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.1em]")
        for r in computed.values():
            if r.derived:
                L.append(rf"\item \texttt{{\small {esc(r.name)}}}: "
                         rf"\texttt{{\small {esc(r.inputs[0])}}}")
        L.append(r"\end{itemize}")

    if op.estimates:
        L.append(r"\textbf{Estimativas registradas, n\~ao usadas em nenhum c\'alculo:}")
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.2em]")
        for e in op.estimates:
            L.append(rf"\item \texttt{{{esc(e.key)}@{esc(e.period)}}} entre "
                     rf"{brn(e.low)} e {brn(e.high)} ({esc(e.accounting_basis.value)}). "
                     rf"{esc(e.derivation)} \textit{{N\~ao reportado porque: "
                     rf"{esc(e.why_not_reported)}.}}")
        L.append(r"\end{itemize}")
    return L


def _reconciliacao(op: CreditOpinion, computed) -> list[str]:
    recs = M.reconcile(op, computed)
    if not recs:
        return []
    L = [r"\section*{3b. Reconcilia\c{c}\~ao --- o \'indice do emissor contra a nossa conta}"]
    L.append(r"\begin{longtable}{@{}L{5.2cm}RRRL{3.4cm}@{}}")
    L.append(r"\toprule \textbf{\'Indice} & \textbf{Emissor} & \textbf{Nosso} & "
             r"\textbf{$\Delta$} & \textbf{Veredito} \\ \midrule \endhead")
    for r in recs:
        nosso = brn(r.computed, 3)
        delta = brn(r.computed - r.reported, 3) if r.computed is not None else "---"
        if r.computed is not None and r.computed >= r.reported:
            delta = "+" + delta
        L.append(rf"\texttt{{\small {esc(r.key)}}}@{esc(r.period)} (p.{r.page}) & "
                 rf"{brn(r.reported, 3)} & {nosso} & {delta} & "
                 rf"\textbf{{\small {esc(r.status.value)}}} \\")
    L.append(r"\bottomrule\end{longtable}")
    for r in recs:
        if r.note:
            L.append(rf"\textbullet\ \texttt{{{esc(r.key)}}}: {esc(r.note)}")
    L.append(r"\metodologia{Concord\^ancia dentro do arredondamento prova que os "
             r"componentes extra\'idos s\~ao os mesmos que o emissor usou --- valida a "
             r"extra\c{c}\~ao inteira. Diverg\^encia al\'em disso \'e onde se pega uma "
             r"companhia redefinindo EBITDA.}")
    return L


def _instrumentos(op: CreditOpinion) -> list[str]:
    if not op.instruments:
        return []
    L = [r"\section*{4. Instrumentos}"]
    L.append(r"\begin{longtable}{@{}L{2.0cm}L{1.6cm}RL{1.3cm}RL{2.6cm}L{1.5cm}L{2.0cm}@{}}")
    L.append(r"\toprule \textbf{C\'odigo} & \textbf{Emiss\~ao} & \textbf{R\$ mm} & "
             r"\textbf{\'Indice} & \textbf{Taxa} & \textbf{vs. bench.} & "
             r"\textbf{12.431} & \textbf{Garantia} \\ \midrule \endhead")
    for i in op.instruments:
        em = (f"{i.issue_number}\\textordfeminine" + (f" s{i.series}" if i.series else "")
              if i.issue_number else "---")
        # Sem code/ISIN/numero, o label descritivo identifica a emissao.
        cod = esc(i.code) if i.code else (rf"{{\small {esc(i.label)}}}" if i.label else "---")
        amt = brn(i.amount_mm, 0)
        # Swap na escritura: contratual -> efetivo, ambos visiveis.
        idx = (rf"{esc(i.index)}$\to${esc(i.swap_to_index)}" if i.swap_to_index
               else (esc(i.index) if i.index else "---"))
        sp = bps(i.spread_bps)
        bm = (f"{bps(i.benchmark_spread_bps)} vs {esc(i.benchmark)}"
              if i.benchmark_spread_bps is not None else "---")
        inc = {True: "sim", False: "n\\~ao",
               None: r"\textbf{\small n\~ao estab.}"}[i.incentivada_12431]
        L.append(rf"{cod} & {em} & {amt} & "
                 rf"{{\small {idx}}} & {sp} & {{\small {bm}}} & "
                 rf"{inc} & {{\small {esc(i.guarantee.value)}}} \\")
    L.append(r"\bottomrule\end{longtable}")
    return L


def _tributario(op: CreditOpinion) -> list[str]:
    exempt = [i for i in op.instruments
              if i.incentivada_12431 and i.index == "IPCA"
              and i.spread_bps is not None and i.benchmark_spread_bps is not None]
    if not exempt:
        return []
    L = [r"\section*{4b. Equival\^encia tribut\'aria das incentivadas (PF)}"]
    L.append(r"O IR incide sobre o retorno \textbf{nominal}, que inclui a corre\c{c}\~ao "
             r"do IPCA --- n\~ao sobre a taxa real. O \textit{gross-up} ing\^enuo "
             r"($\text{real}/(1-\text{IR})$) subestima a isenta, e o erro cresce com a "
             r"infla\c{c}\~ao.")
    for i in exempt:
        er = i.spread_bps / 1e4
        br = er - i.benchmark_spread_bps / 1e4
        nome = i.code or f"{i.issue_number}\\textordfeminine\\ emiss\\~ao"
        L.append(rf"\textbf{{{esc(nome) if i.code else nome}}} --- IPCA+{brpct(er)}, "
                 rf"{bps(i.benchmark_spread_bps)} vs {esc(i.benchmark)} "
                 rf"($\Rightarrow$ benchmark a {brpct(br)} real bruto)")
        L.append(r"\begin{center}\begin{tabular}{@{}RRRRR@{}}")
        L.append(r"\toprule \textbf{Infla\c{c}\~ao} & \textbf{Bench. l\'iq.} & "
                 r"\textbf{Ganho da isenta} & \textbf{Conta ing\^enua} & "
                 r"\textbf{Bench. p/ empatar} \\ \midrule")
        for infl in (0.03, 0.045, 0.06):
            c = T.compare(er, br, infl, ir=0.15)
            L.append(rf"{brpct(infl, 1)} & {brpct(c.benchmark_net_real)} & "
                     rf"\textbf{{{bps(c.pickup_bps)}}} & {bps(c.naive_pickup_bps)} & "
                     rf"{brpct(c.breakeven_benchmark_real)} \\")
        L.append(r"\bottomrule\end{tabular}\end{center}")
    L.append(r"\metodologia{Spread negativo contra o soberano \'e normal numa isenta "
             r"para pessoa f\'isica. Para PJ a al\'iquota reduzida de 15\% estreita "
             r"muito a vantagem --- confirmar com assessoria tribut\'aria.}")
    return L


def _covenants(op: CreditOpinion, computed) -> list[str]:
    if not op.covenants:
        return [r"\section*{5. Covenants}",
                r"\textit{Nenhum covenant financeiro identificado nos documentos lidos. "
                r"Aus\^encia de covenant n\~ao \'e aus\^encia de risco: \'e aus\^encia de "
                r"gatilho contratual que force a\c{c}\~ao antes da deteriora\c{c}\~ao.}"]
    checks = M.check_covenants(op, computed)
    L = [r"\section*{5. Covenants --- limiar contratual contra a nossa conta}"]
    L.append(r"\begin{longtable}{@{}L{3.0cm}L{2.2cm}RL{2.8cm}L{2.6cm}L{2.2cm}@{}}")
    L.append(r"\toprule \textbf{Covenant} & \textbf{Credor} & \textbf{Observado} & "
             r"\textbf{Limite} & \textbf{Veredito} & \textbf{Declarado} \\ \midrule \endhead")
    for c in checks:
        obs = brn(c.observed, 3)
        if c.threshold is None:
            lim = rf"{esc(c.operator)} \textbf{{n\~ao divulg.}}"
            verd = r"\textit{indecid\'ivel}"
        else:
            lim = f"{esc(c.operator)} {brn(c.threshold, 2)}"
            verd = ("---" if c.passes is None else
                    ("cumpre" if c.passes else r"{\bfseries\color{vermelhoruim} DESCUMPRIDO}"))
        L.append(rf"{esc(c.covenant_id)} & {esc(c.creditor)} & {obs} & {lim} & {verd} & "
                 rf"{{\small {esc(c.declared_status)}}} \\")
    L.append(r"\bottomrule\end{longtable}")

    # Headroom so interessa quando ha noticia: quebra confirmada, ou limiar
    # desconhecido. Um covenant cumprido com folga nao merece paragrafo.
    for cov in op.covenants:
        if cov.status.value == "compliant" and cov.threshold is not None:
            continue
        hr = M.headroom_to_covenant(op, cov.id, computed, op.reference_period,
                                    f"LTM_{op.reference_period}")
        L.append(rf"	extbf{{Headroom.}} {esc(hr)}")
    if any(c.undisclosed for c in checks):
        L.append(r"\metodologia{Um covenant reconhecido e n\~ao quantificado n\~ao \'e um "
                 r"covenant ausente. A dist\^ancia at\'e a parede \'e desconhecida, "
                 r"n\~ao infinita.}")
    return L


def _riscos(op: CreditOpinion) -> list[str]:
    L = [r"\section*{6. Riscos}"]
    for r in sorted(op.risks, key=lambda x: x.rank):
        L.append(rf"\textbf{{{r.rank}. {esc(r.title)}}} --- severidade "
                 rf"{esc(r.severity.value)}, probabilidade {esc(r.probability)}. "
                 rf"Gatilhos: {esc(', '.join(r.trigger_ids)) or '---'}.")
        if r.mitigants:
            L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.1em]")
            L.extend(rf"\item \textit{{Mitigante:}} {esc(m)}" for m in r.mitigants)
            L.append(r"\end{itemize}")
    return L


def _premio(op: CreditOpinion) -> list[str]:
    o = op.opinion
    L = [r"\section*{7. Pr\^emio exigido}"]
    if o.required_spread:
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.15em]")
        for s in o.required_spread:
            b = f" ({esc(s.benchmark_note)})" if s.benchmark_note else ""
            L.append(rf"\item \textbf{{{esc(s.index)}, {s.tenor_years:g} anos:}} "
                     rf"{bps(s.min_spread_bps)} a {bps(s.max_spread_bps)}{b}")
        L.append(r"\end{itemize}")
    else:
        L.append(r"\textit{n\~ao computado}")
    L.append(r"\metodologia{Isto \'e o spread que se exigiria para o risco medido. "
             r"N\~ao \'e uma afirma\c{c}\~ao de que o spread praticado compensa --- sem "
             r"pre\c{c}o de secund\'ario, essa segunda pergunta n\~ao tem resposta.}")
    return L


def _monitores(op: CreditOpinion) -> list[str]:
    if not op.triggers:
        return []
    L = [r"\section*{8. Monitores}"]
    L.append(r"\begin{longtable}{@{}L{2.6cm}L{1.3cm}L{6.4cm}L{1.6cm}L{3.4cm}@{}}")
    L.append(r"\toprule \textbf{ID} & \textbf{Tipo} & \textbf{Condi\c{c}\~ao} & "
             r"\textbf{Sever.} & \textbf{A\c{c}\~ao} \\ \midrule \endhead")
    for t in op.triggers:
        if t.kind == "metric":
            cond = (rf"\texttt{{\small {esc(t.metric_key)} {esc(t.operator)} {t.threshold}}} "
                    rf"[{esc(t.accounting_basis.value)}]")
        else:
            cond = esc(t.description) + (rf" (ref.\ {esc(t.external_ref)})" if t.external_ref else "")
        L.append(rf"\texttt{{\small {esc(t.id)}}} & {esc(t.kind)} & {{\small {cond}}} & "
                 rf"{esc(t.severity.value)} & {{\small {esc(t.action_if_fired)}}} \\")
    L.append(r"\bottomrule\end{longtable}")
    return L


def _lacunas(op: CreditOpinion) -> list[str]:
    L = [r"\section*{9. Lacunas}"]
    blocking = [g for g in op.data_gaps if g.blocking]
    outras = [g for g in op.data_gaps if not g.blocking]
    if blocking:
        L.append(r"\textbf{Bloqueantes.}")
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.15em]")
        L.extend(rf"\item \textbf{{{esc(g.item)}}} --- {esc(g.why_it_matters)}" for g in blocking)
        L.append(r"\end{itemize}")
    if outras:
        L.append(r"\textbf{N\~ao bloqueantes.}")
        L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=0.1em]")
        L.extend(rf"\item {esc(g.item)} --- {esc(g.why_it_matters)}" for g in outras)
        L.append(r"\end{itemize}")
    if not op.data_gaps:
        L.append(r"\textit{Nenhuma registrada.}")
    return L


def _bear(op: CreditOpinion) -> list[str]:
    return [r"\section*{10. Argumento contra a pr\'opria conclus\~ao}",
            esc(op.opinion.bear_case)]


def _apendice(op: CreditOpinion) -> list[str]:
    """Trilha de auditoria. Num PDF que circula, e o que separa um parecer de
    um texto opinativo: cada numero com a pagina onde foi lido."""
    L = [r"\clearpage", r"\section*{Ap\^endice A --- Fatos verificados}"]
    L.append(r"Cada linha foi conferida por \texttt{credit/verify.py} contra a p\'agina "
             r"citada: o n\'umero existe naquela p\'agina, e o r\'otulo mais pr\'oximo "
             r"dele \'e o r\'otulo declarado.")
    L.append(r"\begin{longtable}{@{}L{3.6cm}RL{1.6cm}L{2.4cm}L{3.6cm}R@{}}")
    L.append(r"\toprule \textbf{Chave} & \textbf{Valor} & \textbf{Per\'iodo} & "
             r"\textbf{Base} & \textbf{Se\c{c}\~ao} & \textbf{P\'ag.} \\ \midrule \endhead")
    for f in op.facts:
        dec = {"units": 0, "thousands": 0, "millions": 1}[f.scale]
        L.append(rf"\texttt{{\small {esc(f.key)}}} & {brn(f.value, dec)} & "
                 rf"{esc(f.period)} & {{\small {esc(f.accounting_basis.value)}}} & "
                 rf"{{\small {esc(f.provenance.section)}}} & {f.provenance.page} \\")
    for rm in op.reported_metrics:
        L.append(rf"\texttt{{\small {esc(rm.key)}}}$^\dagger$ & {brn(rm.value, rm.decimals)} & "
                 rf"{esc(rm.period)} & {{\small {esc(rm.accounting_basis.value)}}} & "
                 rf"{{\small {esc(rm.provenance.section)}}} & {rm.provenance.page} \\")
    L.append(r"\bottomrule\end{longtable}")
    if op.reported_metrics:
        L.append(r"$^\dagger$ \'Indice publicado pelo pr\'oprio emissor, n\~ao calculado "
                 r"por n\'os. Consta da se\c{c}\~ao 3b.")
    L.append(r"\metodologia{Escalas: valores em R\$ milh\~oes, salvo quando o fato "
             r"declara outra escala. \texttt{metrics.py} normaliza antes de qualquer "
             r"soma ou quociente.}")
    return L


def render_tex(op: CreditOpinion) -> str:
    computed = _metrics(op)
    L: list[str] = []
    L += _header(op)
    L += _recomendacao(op)
    L += [r"\section*{2. Tese}", esc(op.opinion.thesis)]
    L += _indices(op, computed)
    L += _reconciliacao(op, computed)
    L += _instrumentos(op)
    L += _tributario(op)
    L += _covenants(op, computed)
    L += _riscos(op)
    L += _premio(op)
    L += _monitores(op)
    L += _lacunas(op)
    L += _bear(op)
    L += _apendice(op)
    L.append(r"\end{document}")
    return "\n\n".join(L) + "\n"


def sanity(tex: str) -> list[str]:
    """Sem compilador nesta maquina. Checagens baratas que pegam o erro comum."""
    problems = []
    if tex.count(r"\begin{document}") != 1 or tex.count(r"\end{document}") != 1:
        problems.append("document mal delimitado")
    for env in ("longtable", "tabular", "itemize", "center"):
        b, e = tex.count(rf"\begin{{{env}}}"), tex.count(rf"\end{{{env}}}")
        if b != e:
            problems.append(f"ambiente {env}: {b} begin x {e} end")
    if tex.count("{") != tex.count("}"):
        problems.append(f"chaves desbalanceadas: {tex.count('{')} x {tex.count('}')}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(prog="credit.latex")
    ap.add_argument("json", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    a = ap.parse_args()
    op = CreditOpinion.model_validate_json(a.json.read_text(encoding="utf-8"))
    tex = render_tex(op)
    sys.stdout.reconfigure(encoding="utf-8")
    if problems := sanity(tex):
        for p in problems:
            print(f"AVISO: {p}", file=sys.stderr)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(tex, encoding="utf-8")
    print(f"escrito em {a.out}  ({len(tex):,} bytes)")
    print(f"compile com:  pdflatex -interaction=nonstopmode {a.out.name} && "
          f"pdflatex {a.out.name}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
