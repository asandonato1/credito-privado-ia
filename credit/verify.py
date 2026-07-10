"""Verificador de fatos: confere cada Fact contra a pagina do PDF.

Procedencia nao e verificacao. Nada impede um LLM de escrever value=1021.2 com
a pagina certa e o numero errado, ou o inverso. O esquema garante que existe
citacao; este modulo garante que a citacao confere.

Depois disto, o pipeline nao confia no modelo em ponto nenhum: ele propoe,
o Python confere.

Uso:  python -m credit.verify
"""

from __future__ import annotations

import re
import statistics
import subprocess
import unicodedata
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .schema import CreditOpinion, Fact, ReportedMetric


class Verdict(str, Enum):
    CONFIRMED = "CONFIRMADO"          # achado na pagina citada (apos offset)
    WRONG_PAGE = "PAGINA ERRADA"      # existe no doc, noutra pagina
    NOT_FOUND = "NAO ENCONTRADO"      # nao existe no documento -> DataGap
    AMBIGUOUS = "AMBIGUO"             # aparece em muitas paginas


class LabelVerdict(str, Enum):
    OK = "rotulo ok"                  # o rotulo mais proximo e o esperado
    MISMATCH = "rotulo alheio"        # outro rotulo esta mais perto
    SIGN_MISMATCH = "sinal errado"    # rotulo certo, sinal contrario ao rotulo
    ABSENT = "sem rotulo"             # nenhum rotulo conhecido na janela
    NO_LEXICON = "sem lexico"         # nao ha padrao cadastrado p/ esta key
    SKIPPED = "-"                     # numero nem foi achado na pagina


# Lexico: key -> como o rotulo aparece num release brasileiro.
# Sem acento: o texto e normalizado para ASCII antes do casamento.
LABELS: dict[str, list[str]] = {
    "revenue": [r"receita liquida", r"receita de vendas"],
    "ebitda": [r"\bebitda\b"],
    "net_income": [r"lucro liquido", r"prejuizo liquido"],
    "net_debt": [r"divida liquida"],
    # No release a divida bruta se chama 'divida bruta'; no ITR da CVM ela e
    # a soma de 'Emprestimos e financiamentos' (circulante + nao circulante).
    # Sem o segundo padrao, todo fato tirado do balanco cai em NO_LEXICON.
    #
    # A Klabin escreve 'Emprestimos, financiamentos e debentures' -- com
    # virgula. O padrao com 'e' nao casava, e o fato que sustenta a derivacao
    # de `net_debt` entrava com rotulo ABSENT, isto e, SEM verificacao
    # semantica. O separador e ortografia, nao semantica.
    "gross_debt": [r"divida bruta", r"emprestimos[, ]+e? ?financiamentos"],
    # 'caixa' nu seria fatal: casa 'geracao de caixa', 'fluxo de caixa' e
    # rouba numeros alheios. Ancoras: inicio de linha (a prosa quebra "O" /
    # "caixa da Companhia...") ou sintagma completo.
    "cash": [r"disponibilidades", r"caixa e equivalentes", r"caixa e aplicacoes",
             r"caixa da companhia", r"\bo caixa\b", r"^caixa\b"],
    # 'circulante' nu casaria dentro de 'ativo circulante' e 'nao circulante',
    # roubando numeros do ativo e do longo prazo. 'passivo circulante' e seguro
    # (nao e substring de 'passivo nao circulante').
    #
    # LIMITE CONHECIDO: no balanco do ITR a linha de divida de curto prazo se
    # chama 'Emprestimos e financiamentos' -- exatamente como a de longo prazo.
    # O que as distingue e a SECAO, e `label_check` so enxerga a linha. Um fato
    # de short_term_debt citado no balanco sai MISMATCH apontando gross_debt.
    # Isso e um aviso correto: cite a tabela de endividamento do release, ou a
    # nota explicativa que abre o cronograma, onde o rotulo e inequivoco.
    "short_term_debt": [r"curto prazo", r"passivo circulante"],
    "net_financial_expense": [r"resultado financeiro", r"despesa financeira",
                              r"despesas financeiras"],
    # 'encargos' nu casaria 'encargos de arrendamento', 'encargos tributarios',
    # 'encargos sucumbenciais' -- todos alheios ao servico da divida. Os padroes
    # exigem o complemento que os prende a emprestimos.
    "interest_expense": [r"juros e encargos", r"juros sobre emprestimos",
                         r"despesas com juros", r"encargos de divida",
                         r"encargos sobre emprestimos", r"encargos dos financiamentos"],
    "equity": [r"patrimonio liquido"],
    "capex": [r"\bcapex\b", r"investimentos"],
    # Indices reportados pelo emissor. Padroes mais LONGOS que os dos
    # componentes: 'divida liquida' e substring de 'divida liquida/ebitda',
    # e a distancia empataria em zero. O desempate por especificidade em
    # _distance resolve.
    # Padroes curtos o bastante para caber numa linha: a frase completa
    # "divida liquida sobre EBITDA" costuma quebrar entre linhas na prosa,
    # e ai so sobra "liquida sobre EBITDA" na linha do numero.
    "net_debt_to_ebitda": [r"divida liquida sobre ebitda", r"liquida sobre ebitda",
                           r"divida liquida ?/ ?ebitda", r"liquida ?/ ?ebitda",
                           r"\balavancagem\b"],
    "debt_to_capital": [r"divida liquida/ *\(divida liquida \+ patrimonio liquido\)"],
}

# Rotulos que CARREGAM SINAL. O verificador confere magnitude e rotulo; sem
# isto, nao conferia sinal -- e foi assim que a CSN entrou no pipeline com
# net_income = +555,0 quando o release diz "Prejuizo Liquido de R$ 555,0
# milhoes". O numero estava na pagina, o rotulo mais proximo era o esperado, e
# a conclusao economica era o oposto da verdade.
#
# Convencao: o valor no documento e impresso sem sinal ("555,0"), entao a busca
# usa o modulo. O SINAL vive no `Fact`, e e aqui que ele e cobrado.
#
# Contas de despesa (juros, resultado financeiro) ficam de fora de proposito:
# por convencao do pipeline, despesa e positiva e `metrics.py` conta com isso.
SIGNED_LABELS: dict[str, int] = {
    r"prejuizo liquido": -1,
    r"lucro liquido": +1,
}

# Custo de saltar uma linha, em "caracteres equivalentes". Alto o bastante para
# que um rotulo na MESMA linha vença um rotulo vizinho de outra linha, ainda que
# este esteja mais perto contando caracteres do texto linearizado.
ROW_WEIGHT = 8
MAX_LABEL_DISTANCE = 120


def _ascii(s: str) -> str:
    """NFKD + remove diacriticos. Aplicado ao texto E aos padroes, para que
    os indices de caractere continuem coerentes entre busca e distancia."""
    return "".join(
        c for c in unicodedata.normalize("NFKD", s)
        if not unicodedata.combining(c)
    )


@dataclass(frozen=True)
class LabelCheck:
    verdict: LabelVerdict
    nearest_key: str | None = None
    distance: int | None = None

    def __str__(self) -> str:
        if self.verdict is LabelVerdict.OK:
            return f"{self.verdict.value} (d={self.distance})"
        if self.verdict is LabelVerdict.MISMATCH:
            return f"{self.verdict.value}: '{self.nearest_key}' a d={self.distance}"
        return self.verdict.value


@dataclass(frozen=True)
class FactCheck:
    fact: Fact | ReportedMetric
    verdict: Verdict
    cited_page: int
    found_pages: list[int]
    matched_text: str | None = None
    label: LabelCheck = LabelCheck(LabelVerdict.SKIPPED)

    @property
    def is_ratio(self) -> bool:
        return isinstance(self.fact, ReportedMetric)

    @property
    def sound(self) -> bool:
        """Numero na pagina certa E rotulado corretamente."""
        return self.verdict is Verdict.CONFIRMED and self.label.verdict is LabelVerdict.OK

    def __str__(self) -> str:
        loc = ",".join(map(str, self.found_pages[:6])) or "-"
        flag = " " if self.sound else "!"
        tag = "~" if self.is_ratio else " "   # ~ = indice reportado, nao componente
        val = (f"{self.fact.value:>9,.2f}x" if self.is_ratio
               else f"{self.fact.value:>10,.1f}")
        return (f" {flag}{self.verdict.value:<16}{tag}{self.fact.key:<21}"
                f"{val}  p.{self.cited_page:<3} "
                f"[{loc:<12}] {self.label}")


def load_pages(pdf: Path, mode: str = "-table") -> list[str]:
    """Uma chamada so; pdftotext separa paginas com form feed (\\f).

    `-table` (Xpdf 4, nao existe no poppler) reconstroi linhas de tabela: o
    rotulo volta para a mesma linha do seu valor. Com `-layout`, 'Divida Bruta'
    e '16.297,0' ficam separados por 46 espacos de preenchimento, enquanto
    'Curto Prazo', da linha DE BAIXO, fica a 21 caracteres -- e vence.
    """
    out = subprocess.run(
        ["pdftotext", mode, "-enc", "UTF-8", str(pdf), "-"],
        capture_output=True, check=True,
    )
    return out.stdout.decode("utf-8", errors="replace").split("\f")


def _dedup(seq: list[str]) -> list[str]:
    seen, uniq = set(), []
    for s in seq:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    return uniq


def br_variants(value: float) -> list[str]:
    """Como o numero pode estar escrito num release brasileiro."""
    out = []
    for decimals in (1, 2):
        # 15377.1 -> "15.377,1"
        s = f"{value:,.{decimals}f}"
        out.append(s.replace(",", "\x00").replace(".", ",").replace("\x00", "."))
        # sem separador de milhar: "15377,1"
        out.append(f"{value:.{decimals}f}".replace(".", ","))
    if float(value).is_integer():
        s = f"{value:,.0f}"
        out.append(s.replace(",", "."))
        out.append(f"{value:.0f}")
    return _dedup(out)


def ratio_variants(value: float) -> list[str]:
    """Indices vem grafados com 'x': '3,72x', '4,2x'.

    Buscar o 'x' primeiro nao e cosmetico. Um '4,2' nu casa dentro de '4,2%'
    -- qualquer percentual da pagina -- e o numero seria dado como encontrado
    em meia duzia de paginas, disparando AMBIGUO. O sufixo desambigua.
    """
    bare = [f"{value:.{d}f}".replace(".", ",") for d in (2, 1)]
    return _dedup([f"{b}x" for b in bare] + bare)


def variants_for(item: Fact | ReportedMetric) -> list[str]:
    """Busca pelo MODULO do valor.

    O documento imprime 'Prejuizo Liquido de R$ 555,0 milhoes', nunca
    '-555,0'. O sinal e semantica do rotulo, nao grafia do numero: quem o
    cobra e `label_check` via SIGNED_LABELS. Procurar '-555,0' devolveria
    NAO ENCONTRADO para um fato perfeitamente correto.
    """
    v = abs(item.value)
    return ratio_variants(v) if isinstance(item, ReportedMetric) else br_variants(v)


def _num_pattern(variant: str) -> str:
    """(?<![\\d.,]) impede casar 21,2 dentro de 121,25.
    (?![\\d,%]) impede casar 4,2 dentro de '4,2%' -- qualquer percentual da
    pagina daria o numero como encontrado, e o veredito viraria AMBIGUO."""
    return r"(?<![\d.,])" + re.escape(variant) + r"(?![\d,%])"


def find_pages(pages: list[str], value: float,
               variants: list[str] | None = None) -> tuple[list[int], str | None]:
    """Paginas (1-indexadas no PDF) onde o numero aparece como token isolado."""
    hits: list[int] = []
    matched: str | None = None
    for variant in (variants or br_variants(abs(value))):
        pat = re.compile(_num_pattern(variant))
        page_hits = [i for i, txt in enumerate(pages, 1) if pat.search(txt)]
        if page_hits:
            hits = page_hits
            matched = variant
            break  # a variante mais canonica que casar ja basta
    return hits, matched


Cell = tuple[int, int, int]  # (linha, col_inicio, col_fim)


def _cells(pattern: str, lines: list[str]) -> list[Cell]:
    return [
        (row, m.start(), m.end())
        for row, line in enumerate(lines)
        for m in re.finditer(pattern, line)
    ]


def _distance(num: Cell, lab: Cell) -> int:
    """Distancia 2D na grade de caracteres. Saltar linha custa ROW_WEIGHT.

    O texto com layout preservado e uma grade monoespacada que aproxima a
    pagina: a coluna e proxy de x, a linha e proxy de y. Contar so caracteres
    achata as duas dimensoes numa e faz a linha de baixo parecer vizinha.
    """
    row_cost = ROW_WEIGHT * abs(num[0] - lab[0])
    if num[2] <= lab[1]:
        col_gap = lab[1] - num[2]
    elif lab[2] <= num[1]:
        col_gap = num[1] - lab[2]
    else:
        col_gap = 0  # colunas se sobrepoem
    return row_cost + col_gap


def label_check(page_text: str, item: Fact | ReportedMetric) -> LabelCheck:
    """O ROTULO MAIS PROXIMO VENCE, e o MAIS ESPECIFICO desempata.

    'Existe um rotulo por perto' e teste fraco: numa tabela densa, quase todo
    rotulo esta por perto. A pergunta certa e de quem aquele numero e. Se o
    rotulo vencedor nao for o esperado, dizemos qual foi -- que e exatamente
    o erro que um LLM comete: acerta o numero e o pendura no rotulo vizinho.

    Desempate por comprimento: 'divida liquida' e substring de 'divida liquida
    sobre ebitda', logo ambos casam a distancia zero do 4,2x. Sem preferir o
    padrao mais longo, todo indice reportado seria atribuido ao componente.
    """
    if item.key not in LABELS:
        return LabelCheck(LabelVerdict.NO_LEXICON)

    lines = _ascii(page_text).lower().splitlines()

    # UNIAO de todas as variantes, nao a primeira que casar. Um indice aparece
    # como "3,72x" na prosa (onde o rotulo quebra entre linhas) e como "3,72"
    # na tabela (onde rotulo e valor se alinham). Parar na primeira variante
    # escolhe a prosa e perde a tabela -- que e justamente onde o rotulo prova
    # a quem o numero pertence.
    num_cells: list[Cell] = []
    for variant in variants_for(item):
        num_cells.extend(_cells(_num_pattern(variant), lines))
    if not num_cells:
        return LabelCheck(LabelVerdict.SKIPPED)

    # Guarda o PADRAO, nao so a chave: 'lucro liquido' e 'prejuizo liquido'
    # apontam para a mesma key `net_income` e exigem sinais opostos.
    label_cells: list[tuple[str, str, Cell]] = []
    for key, patterns in LABELS.items():
        for p in patterns:
            label_cells.extend((key, p, c) for c in _cells(p, lines))
    if not label_cells:
        return LabelCheck(LabelVerdict.ABSENT)

    # Candidatos: (mesma_linha, distancia, -comprimento, key)
    #
    # MESMA LINHA domina tudo. Numa tabela, o rotulo da linha e o dono do
    # numero, ainda que 40 colunas de preenchimento o afastem -- enquanto um
    # rotulo qualquer de um paragrafo vizinho pode estar a 16 caracteres por
    # coincidencia.
    #
    # O comprimento so desempata DEPOIS, e so faz sentido entre rotulos que se
    # sobrepoem: 'ebitda' esta contido em 'divida liquida/ebitda', e o mais
    # longo e o dono. Entre rotulos disjuntos que empatam em distancia, o
    # comprimento nao significa nada -- por isso a linha vem primeiro.
    candidates = [
        (nc[0] != lc[0], _distance(nc, lc), -(lc[2] - lc[1]), key, pat)
        for nc in num_cells
        for key, pat, lc in label_cells
    ]
    if not candidates:
        return LabelCheck(LabelVerdict.ABSENT)

    _, best_dist, neg_len, best_key, best_pat = min(candidates)

    if best_dist > MAX_LABEL_DISTANCE:
        return LabelCheck(LabelVerdict.ABSENT, best_key, best_dist)
    if best_key != item.key:
        return LabelCheck(LabelVerdict.MISMATCH, best_key, best_dist)

    # Rotulo certo. Falta o sinal: 'Prejuizo Liquido de R$ 555,0 milhoes' exige
    # value < 0. Um numero certo com o sinal invertido nao e um detalhe -- e a
    # diferenca entre lucro e perda.
    expected = SIGNED_LABELS.get(best_pat)
    if expected is not None and item.value != 0:
        if (item.value > 0) != (expected > 0):
            return LabelCheck(LabelVerdict.SIGN_MISMATCH, best_key, best_dist)

    return LabelCheck(LabelVerdict.OK, best_key, best_dist)


def calibrate_offset(op: CreditOpinion, pages: list[str]) -> int:
    """offset = pagina_no_pdf - pagina_citada. Compatibilidade: usa op.facts."""
    return calibrate_offset_for(op.facts, pages)


def calibrate_offset_for(facts, pages: list[str]) -> int:
    """offset = pagina_no_pdf - pagina_citada.

    Usa apenas fatos que aparecem em UMA pagina: sao os unicos que informam
    o deslocamento sem ruido. A mediana resiste a um outlier.

    Recebe a lista de fatos (nao o CreditOpinion) porque numa analise
    multi-documento cada PDF tem o SEU offset: a capa sem texto do release
    desloca +1, o ITR imprime 'PAGINA: 69 de 115' na pagina 70 e desloca -1.
    Calibrar com os fatos do documento errado envenena a mediana.
    """
    deltas = []
    for f in facts:
        found, _ = find_pages(pages, f.value)
        if len(found) == 1:
            deltas.append(found[0] - f.provenance.page)
    if not deltas:
        return 0
    return int(statistics.median(deltas))


def _check_items(items, pages: list[str], offset: int, max_pages: int) -> list[FactCheck]:
    checks = []
    for item in items:
        found, matched = find_pages(pages, item.value, variants_for(item))
        target = item.provenance.page + offset

        if not found:
            v = Verdict.NOT_FOUND
        elif target in found:
            v = Verdict.CONFIRMED
        elif len(found) > max_pages:
            v = Verdict.AMBIGUOUS
        else:
            v = Verdict.WRONG_PAGE

        # So faz sentido perguntar "de quem e este numero" na pagina citada.
        lc = (label_check(pages[target - 1], item)
              if v is Verdict.CONFIRMED else LabelCheck(LabelVerdict.SKIPPED))

        checks.append(FactCheck(item, v, item.provenance.page, found, matched, lc))
    return checks


def verify(op: CreditOpinion, pdf: Path, offset: int | None = None,
           max_pages: int = 5) -> tuple[list[FactCheck], int]:
    pages = load_pages(pdf)
    if offset is None:
        offset = calibrate_offset(op, pages)
    items = [*op.facts, *op.reported_metrics]
    return _check_items(items, pages, offset, max_pages), offset


class UnresolvedDocument(RuntimeError):
    """provenance.document nao casa com nenhum (ou casa com varios) PDF dados."""


def resolve_document(doc: str, pdfs: list[Path]) -> Path:
    """Liga `provenance.document` ao arquivo. Nome exato, ou stem contido.

    Deliberadamente sem casamento difuso. Se a citacao nao identifica o
    arquivo sem ambiguidade, o fato nao tem procedencia utilizavel, e adivinhar
    qual PDF o analista quis dizer e o oposto do que este modulo existe para
    fazer.
    """
    d = doc.lower()
    for p in pdfs:
        if p.name.lower() == d:
            return p
    hits = [p for p in pdfs if p.stem.lower() in d or p.name.lower() in d]
    if len(hits) == 1:
        return hits[0]
    nomes = ", ".join(p.name for p in pdfs)
    razao = "nenhum" if not hits else f"{len(hits)} documentos"
    raise UnresolvedDocument(
        f"provenance.document={doc!r} casa com {razao}. "
        f"Use o nome exato do arquivo. Disponiveis: {nomes}"
    )


def verify_multi(op: CreditOpinion, pdfs: list[Path],
                 max_pages: int = 5) -> tuple[list[FactCheck], dict[str, int]]:
    """Cada fato e conferido contra o documento que ELE cita.

    Uma analise de credito seria le mais de um arquivo: o EBITDA sai do
    release, a despesa de juros e o cronograma de amortizacao saem do ITR.
    Conferir tudo contra um unico PDF marcaria como NAO ENCONTRADO todo fato
    lido no outro -- e o caminho barato para exit 0 voltaria a ser emitir
    menos fatos, exatamente o incentivo que `requirements.py` existe para
    fechar.

    Com um unico PDF o comportamento e o antigo: `provenance.document` e
    ignorado, para nao quebrar os casos ja escritos com titulos em prosa.
    """
    if len(pdfs) == 1:
        checks, off = verify(op, pdfs[0], max_pages=max_pages)
        return checks, {pdfs[0].name: off}

    items = [*op.facts, *op.reported_metrics]
    by_doc: dict[Path, list] = {}
    for item in items:
        by_doc.setdefault(resolve_document(item.provenance.document, pdfs), []).append(item)

    checks: list[FactCheck] = []
    offsets: dict[str, int] = {}
    for pdf, group in by_doc.items():
        pages = load_pages(pdf)
        # Cada PDF tem o seu deslocamento; calibra so com os fatos deste doc.
        facts_only = [i for i in group if not isinstance(i, ReportedMetric)]
        offsets[pdf.name] = calibrate_offset_for(facts_only or group, pages)
        checks += _check_items(group, pages, offsets[pdf.name], max_pages)

    order = {id(i): n for n, i in enumerate(items)}
    checks.sort(key=lambda c: order[id(c.fact)])
    return checks, offsets


def main() -> None:
    from .cases.isa_energia_1t26 import build  # so no uso direto como script

    root = Path(__file__).resolve().parent.parent
    pdf = root / "6574-Earnings-Release-1T26.pdf"
    op = build()

    pages = load_pages(pdf)
    print(f"documento: {pdf.name}  ({len(pages)} paginas)")

    checks, offset = verify(op, pdf)
    print(f"offset calibrado: pagina_pdf = pagina_citada + {offset}\n")

    for c in checks:
        print(c)

    tally: dict[Verdict, int] = {}
    for c in checks:
        tally[c.verdict] = tally.get(c.verdict, 0) + 1

    print("\n--- resumo ---")
    for v in Verdict:
        if v in tally:
            print(f"  numero: {v.value:<16} {tally[v]:>2} / {len(checks)}")
    sound = sum(c.sound for c in checks)
    print(f"  numero E rotulo corretos: {sound} / {len(checks)}")

    bad = [c for c in checks if c.verdict is Verdict.NOT_FOUND]
    if bad:
        print("\n--- fatos que NAO existem no documento (viram DataGap) ---")
        for c in bad:
            print(f"  ! {c.fact.key}@{c.fact.period} = {c.fact.value} "
                  f"({c.fact.accounting_basis.value})")

    mism = [c for c in checks if c.label.verdict is LabelVerdict.MISMATCH]
    if mism:
        print("\n--- numero certo, rotulo suspeito ---")
        for c in mism:
            print(f"  ! {c.fact.key}@{c.fact.period} = {c.fact.value}: o rotulo mais "
                  f"proximo na p.{c.cited_page} e '{c.label.nearest_key}' (d={c.label.distance})")


if __name__ == "__main__":
    main()
