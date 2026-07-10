"""Aritmetica do portfolio. Deterministica, auditavel, fora do LLM.

Fase 1 -- `risk_units` e `factor_exposures`: o que se move junto, e a que.
Fase 2 -- `check_mandate`: quais regras do mandato foram violadas.

A ordem nao e estetica. Um teto que incide sobre o NOME deixa passar tres
transmissoras AAA amarradas ao mesmo processo do TCU: 34% cada uma nao viola um
teto de 35%... e as tres juntas sao 68% de um unico fator.

Regra sem dado NAO E "cumpre". Sai `NOT_CHECKABLE` nomeando o que falta. Um
mandato que exige 200 bps de alpha, avaliado sobre um objeto sem serie de NAV,
tem que dizer "nao sei", e nao aprovar por omissao.

Um emissor exposto a dois fatores conta INTEIRO em cada um. Nao se rateia: se o
TCU decidir contra a RBSE, a posicao inteira se move, nao metade dela. Por isso
a soma das exposicoes por fator excede o book, e isso esta certo -- sao lentes
sobre o mesmo capital, nao fatias dele.
"""

from __future__ import annotations

import math
from collections import defaultdict

from .factors import INDEX_TO_FACTOR, resolve
from .mandate import (
    Finding,
    Mandate,
    Scope,
    StrategyKind,
    Verdict,
    rating_rank,
)
from .schema import FactorExposure, PortfolioAssessment, Position, RiskUnit

TRADING_DAYS = 252


# --------------------------------------------------------------------------
# Fase 1
# --------------------------------------------------------------------------

def issuer_exposure(positions: list[Position]) -> dict[str, float]:
    """Caixa fica de fora: nao e exposicao a emissor nenhum."""
    out: dict[str, float] = defaultdict(float)
    for p in positions:
        if p.sec_type == "CASH":
            continue
        out[p.issuer_key] += abs(p.market_value)
    return dict(out)


def risk_units(a: PortfolioAssessment) -> list[RiskUnit]:
    """Agrupa pelo que se move junto.

    Para credito, a unidade e o emissor. Para derivativos, o subjacente: 4
    opcoes compradas de SPCX e 278 acoes vendidas contra elas nao sao duas
    posicoes, sao um trade long vol delta-hedgeado. Um monitor que as lista em
    linhas separadas mede o risco errado -- o bruto soma, quando na verdade uma
    perna cancela a outra.
    """
    gross_total = a.gross or 1.0
    g: dict[str, list[Position]] = defaultdict(list)
    for p in a.risk_positions:
        g[p.risk_unit].append(p)

    out = []
    for key, ps in g.items():
        gross = sum(abs(p.market_value) for p in ps)
        net = sum(p.market_value for p in ps)
        label = ps[0].underlying or ps[0].issuer_name
        out.append(RiskUnit(key=key, label=label, gross=gross, net=net,
                            share=gross / gross_total,
                            instruments=sorted(p.instrument_code or p.sec_type
                                               for p in ps)))
    return sorted(out, key=lambda u: -u.gross)


def factor_exposures(a: PortfolioAssessment) -> list[FactorExposure]:
    """Duas origens, deliberadamente distintas.

    - Fatores de EMISSOR (regulatorio, setorial, estrutural, contraparte) somam
      o valor INTEIRO de cada emissor que os carrega.
    - Fatores MACRO vem de `Position.index`, papel a papel. O emissor nao tem
      indexador; o instrumento tem. A ISA tem uma debenture em IPCA e outra em
      CDI: etiquetar o EMISSOR como 'IPCA' contaria as duas.
    """
    # Denominador e o PATRIMONIO LIQUIDO, nao a exposicao bruta. Limite de
    # mandato incide sobre o PL (como manda a CVM). Sobre o bruto, um fundo com
    # 80% em caixa mostraria 100% de concentracao no unico emissor que tem.
    gross = a.nav
    per_issuer = issuer_exposure(a.positions)
    names = {p.issuer_key: p.issuer_name for p in a.positions}

    agg: dict[str, float] = defaultdict(float)
    who: dict[str, set[str]] = defaultdict(set)

    for tag in a.issuer_factors:
        val = per_issuer.get(tag.issuer_key, 0.0)
        for fid in tag.factor_ids:
            agg[fid] += val
            who[fid].add(names.get(tag.issuer_key, tag.issuer_key))

    # Indexador EFETIVO, nao contratual. Uma IPCA+ com o juro real vendido em
    # DAP carrega risco de CDI. Usar `p.index` aqui reportaria exposicao a juro
    # real que o gestor nao tem -- o erro que o swap da TAESA expos.
    cov = hedge_coverage(a)
    band = a.mandate.universe.hedge_ratio_band
    for p in a.risk_positions:
        idx = effective_index(p, cov.get(p.instrument_code or ""), band)
        if idx and (fid := INDEX_TO_FACTOR.get(idx)):
            agg[fid] += abs(p.market_value)
            who[fid].add(p.issuer_name)

    out = []
    for fid, val in agg.items():
        f = resolve(fid)
        out.append(FactorExposure(factor_id=fid, label=f.label, kind=f.kind.value,
                                  exposure=val, share=val / gross,
                                  issuers=sorted(who[fid])))
    return sorted(out, key=lambda e: -e.share)


# --------------------------------------------------------------------------
# Hedge: o indexador contratual nao e a exposicao economica
# --------------------------------------------------------------------------

BPS = 1e-4


def rate_dv01(p: Position) -> float | None:
    """Sensibilidade do papel a 1 bp de juro, em moeda base.

    DV01 = duration_de_taxa x valor de mercado x 1bp. Numa CDI+ a duration de
    taxa e ~0 e o DV01 tambem: nao ha o que hedgear com DAP.
    """
    if p.duration_years is None:
        return None
    return p.duration_years * abs(p.market_value) * BPS


def hedge_coverage(a: PortfolioAssessment) -> dict[str, float | None]:
    """Razao de cobertura por instrumento coberto.

    ratio = -(soma dos DV01 dos hedges) / DV01 do papel

    Vender DAP contra uma IPCA+ da DV01 negativo. Razao 1,0 significa juro real
    integralmente neutralizado -- o papel passa a se comportar como CDI+. Razao
    0 significa nenhum hedge; razao 2,0 significa que o gestor ficou VENDIDO em
    juro real, o que tambem viola o mandato, e por isso a banda tem dois lados.

    `None` quando o papel nao informa duration: a cobertura e desconhecida, e
    nao zero.
    """
    por_papel: dict[str, float] = defaultdict(float)
    for h in a.hedges:
        por_papel[h.hedge_of] += h.dv01 or 0.0

    out: dict[str, float | None] = {}
    for p in a.risk_positions:
        if not p.instrument_code:
            continue
        dv = rate_dv01(p)
        if dv is None:
            out[p.instrument_code] = None
        elif dv == 0:
            # CDI+ nao tem juro real a hedgear: cobertura trivialmente completa.
            out[p.instrument_code] = 1.0
        else:
            # `-0.0 / x` e -0.0, e "-0,00x" num relatorio de risco sugere um
            # sinal que nao existe.
            r = -por_papel.get(p.instrument_code, 0.0) / dv
            out[p.instrument_code] = r if r != 0 else 0.0
    return out


def effective_index(p: Position, ratio: float | None,
                    band: tuple[float, float] = (0.90, 1.10)) -> str | None:
    """O indexador que o gestor CARREGA, nao o que a escritura diz.

    Uma IPCA+ com o juro real vendido em DAP e, economicamente, um papel CDI+.
    E o mesmo fenomeno dos swaps CDI<->IPCA da 17a e 18a emissoes da TAESA:
    `Position.index` e o contrato, isto e a exposicao.

    Fora da banda de cobertura o papel nao e nem uma coisa nem outra, e devolver
    'CDI' seria mentir; devolve-se o indexador contratual.
    """
    # Swap na escritura sobrepoe o contratual e independe de DAP: a propria
    # emissao ja trocou o indexador (a debenture da Klabin, a 17a da TAESA).
    if p.swap_to_index:
        return p.swap_to_index
    if p.index != "IPCA" or ratio is None:
        return p.index
    return "CDI" if band[0] <= ratio <= band[1] else "IPCA"


def effective_rate_duration(p: Position, ratio: float | None) -> float | None:
    """Duration de taxa remanescente apos o hedge. O DAP nao toca o spread."""
    if p.duration_years is None:
        return None
    if ratio is None:
        return p.duration_years
    return p.duration_years * (1.0 - ratio)


# --------------------------------------------------------------------------
# Auxiliares de veredito
# --------------------------------------------------------------------------

def _ceiling(rule: str, subject: str, observed: float, limit: float,
             soft: float, scope: Scope = Scope.SNAPSHOT,
             contributors: list[str] | None = None, note: str = "") -> Finding:
    if observed > limit:
        v, n = Verdict.BREACH, note
    elif observed > limit * (1 - soft):
        v, n = Verdict.WARN, note or "dentro do limite, margem fina"
    else:
        v, n = Verdict.PASS, note
    return Finding(rule=rule, subject=subject, scope=scope, verdict=v,
                   observed=observed, limit=limit,
                   contributors=contributors or [], note=n)


def _unchecked(rule: str, subject: str, scope: Scope, missing: list[str],
               note: str = "") -> Finding:
    return Finding(rule=rule, subject=subject, scope=scope,
                   verdict=Verdict.NOT_CHECKABLE, missing=missing,
                   note=note or f"falta: {', '.join(missing)}")


# --------------------------------------------------------------------------
# Fase 2, escopo SNAPSHOT
# --------------------------------------------------------------------------

def _universe(a: PortfolioAssessment) -> list[Finding]:
    u, out = a.mandate.universe, []
    for p in a.positions:
        who = p.instrument_code or p.issuer_name
        # Overlay de hedge: um futuro tem MTM diario ~0 e nenhum rating. Aplicar
        # tamanho minimo ou piso de rating a ele produz violacao inventada.
        eh_overlay = p.is_hedge or p.sec_type == "CASH"

        if p.sec_type not in u.sec_types:
            out.append(Finding(rule="universe.sec_types", subject=who,
                               scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                               contributors=[p.issuer_name],
                               note=f"{p.sec_type} fora do universo permitido "
                                    f"{u.sec_types}"))
        if p.currency not in u.currencies:
            out.append(Finding(rule="universe.currencies", subject=who,
                               scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                               note=f"moeda {p.currency} nao permitida"))
        if u.indices and p.sec_type == "BOND":
            if p.index is None:
                # Num fundo que so admite CDI+ e IPCA+ hedgeada, um papel de
                # indexador desconhecido nao e elegivel nem ineligivel: e um
                # papel que ninguem leu a escritura.
                out.append(_unchecked("universe.indices", who, Scope.SNAPSHOT,
                                      ["Position.index"],
                                      "indexador nao estabelecido; leia a escritura "
                                      "antes de alocar"))
            elif p.index not in u.indices:
                out.append(Finding(rule="universe.indices", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   note=f"indexador {p.index} nao permitido"))

        # Rating so se aplica a credito. Uma opcao nao tem rating, e exigi-lo
        # dela produziria uma violacao inventada.
        if p.sec_type == "BOND":
            if p.rating is None:
                v = Verdict.BREACH if u.forbid_unrated else Verdict.NOT_CHECKABLE
                out.append(Finding(rule="universe.min_rating", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=v,
                                   missing=[] if u.forbid_unrated else ["rating"],
                                   note="sem rating declarado"))
            elif u.min_rating and rating_rank(p.rating) > rating_rank(u.min_rating):
                out.append(Finding(rule="universe.min_rating", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   contributors=[p.issuer_name],
                                   note=f"{p.rating} abaixo do minimo {u.min_rating}"))

        if u.forbid_subordinated:
            if p.subordinated is None and p.sec_type == "BOND":
                out.append(_unchecked("universe.forbid_subordinated", who,
                                      Scope.SNAPSHOT, ["subordinated"],
                                      "senioridade nao estabelecida; leia a escritura"))
            elif p.subordinated:
                out.append(Finding(rule="universe.forbid_subordinated", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   note="subordinada, vedada pelo mandato"))

        if (u.min_position_size and not eh_overlay
                and abs(p.market_value) < u.min_position_size):
            out.append(Finding(rule="universe.min_position_size", subject=who,
                               scope=Scope.SNAPSHOT, verdict=Verdict.WARN,
                               observed=abs(p.market_value), limit=u.min_position_size,
                               note="posicao abaixo do tamanho minimo negociavel"))

    # "Admite IPCA+ COM HEDGE" so obriga a alguma coisa se alguem conferir a
    # cobertura. Sem isto, uma IPCA+ nua passa por todos os outros limites.
    if u.require_hedge_for_indices:
        cov = hedge_coverage(a)
        lo, hi = u.hedge_ratio_band
        for p in a.risk_positions:
            if p.index not in u.require_hedge_for_indices:
                continue
            who = p.instrument_code or p.issuer_name
            # Swap na escritura ja neutraliza o indexador: o hedge e intrinseco
            # ao papel, nao um DAP a ser conferido. E o caso da Klabin.
            if p.swap_to_index and p.swap_to_index != p.index:
                out.append(Finding(
                    rule="universe.require_hedge", subject=who,
                    scope=Scope.SNAPSHOT, verdict=Verdict.PASS,
                    contributors=[p.issuer_name],
                    note=f"swap de escritura ({p.index}→{p.swap_to_index}) neutraliza "
                         "o indexador; nao requer DAP"))
                continue
            r = cov.get(p.instrument_code or "")
            if r is None:
                out.append(_unchecked("universe.require_hedge", who, Scope.SNAPSHOT,
                                      ["Position.duration_years"],
                                      "sem duration nao se calcula cobertura de hedge"))
            elif r < lo:
                nota = ("sem hedge nenhum: o fundo carrega juro real" if r <= 0.01
                        else "hedge insuficiente; juro real residual")
                out.append(Finding(rule="universe.require_hedge", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   observed=r, limit=lo, contributors=[p.issuer_name],
                                   note=nota))
            elif r > hi:
                out.append(Finding(rule="universe.require_hedge", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   observed=r, limit=hi, contributors=[p.issuer_name],
                                   note="sobre-hedge: o fundo ficou VENDIDO em juro real"))
            else:
                out.append(Finding(rule="universe.require_hedge", subject=who,
                                   scope=Scope.SNAPSHOT, verdict=Verdict.PASS,
                                   observed=r, limit=hi,
                                   note="juro real neutralizado; papel se comporta como CDI+"))
    return out


def _concentration(a: PortfolioAssessment) -> list[Finding]:
    """Todo teto e fracao do PATRIMONIO LIQUIDO, nunca da exposicao bruta."""
    c, soft = a.mandate.concentration, a.mandate.governance.soft_margin
    gross = a.nav
    out: list[Finding] = []

    names = {p.issuer_key: p.issuer_name for p in a.positions}
    for key, val in sorted(issuer_exposure(a.positions).items(), key=lambda kv: -kv[1]):
        out.append(_ceiling("concentration.max_per_issuer", names.get(key, key),
                            val / gross, c.max_per_issuer, soft,
                            contributors=[names.get(key, key)]))

    # Fatores macro ficam de fora: `index_caps` ja os governa. Aplicar os dois
    # daria dois vereditos conflitantes sobre o mesmo IPCA.
    for fe in factor_exposures(a):
        if fe.kind == "macro":
            continue
        out.append(_ceiling("concentration.max_per_factor", fe.factor_id,
                            fe.share, c.max_per_factor, soft,
                            contributors=fe.issuers,
                            note=f"{len(fe.issuers)} emissor(es) no mesmo fator"))

    cov = hedge_coverage(a)
    band = a.mandate.universe.hedge_ratio_band
    by_index: dict[str, float] = defaultdict(float)
    quem: dict[str, list[str]] = defaultdict(list)
    for p in a.risk_positions:
        idx = effective_index(p, cov.get(p.instrument_code or ""), band)
        if idx:
            by_index[idx] += abs(p.market_value)
            quem[idx].append(p.issuer_name)
    for idx, cap in c.index_caps.items():
        out.append(_ceiling("concentration.index_caps", idx,
                            by_index.get(idx, 0.0) / gross, cap, soft,
                            contributors=quem.get(idx, []),
                            note="indexador efetivo, pos-hedge"))

    if c.max_per_group:
        by_group: dict[str, float] = defaultdict(float)
        for p in a.risk_positions:
            by_group[p.group_key or p.issuer_key] += abs(p.market_value)
        for gk, val in by_group.items():
            out.append(_ceiling("concentration.max_per_group", gk, val / gross,
                                c.max_per_group, soft))

    if c.max_per_sector:
        by_sector: dict[str, float] = defaultdict(float)
        sem_setor = [p for p in a.risk_positions if not p.sector]
        for p in a.risk_positions:
            if p.sector:
                by_sector[p.sector] += abs(p.market_value)
        for s, val in by_sector.items():
            out.append(_ceiling("concentration.max_per_sector", s, val / gross,
                                c.max_per_sector, soft))
        if sem_setor:
            out.append(_unchecked("concentration.max_per_sector", "carteira",
                                  Scope.SNAPSHOT, ["Position.sector"],
                                  f"{len(sem_setor)} posicao(oes) sem setor: a "
                                  f"concentracao setorial sai subestimada"))

    if c.max_per_risk_unit:
        for ru in risk_units(a):
            out.append(_ceiling("concentration.max_per_risk_unit", ru.label,
                                ru.share, c.max_per_risk_unit, soft,
                                contributors=ru.instruments))
    return out


def _risk(a: PortfolioAssessment) -> list[Finding]:
    r, soft = a.mandate.risk, a.mandate.governance.soft_margin
    gross = a.gross or 1.0
    out: list[Finding] = []

    if r.duration_band:
        cov = hedge_coverage(a)
        com = [p for p in a.risk_positions if p.duration_years is not None]
        sem = [p for p in a.risk_positions
               if p.duration_years is None and p.sec_type == "BOND"]
        if not com:
            out.append(_unchecked("risk.duration_band", "carteira", Scope.SNAPSHOT,
                                  ["Position.duration_years"]))
        else:
            # Duration de taxa DEPOIS do hedge. Medi-la antes diria que um fundo
            # CDI integralmente hedgeado carrega anos de risco de juro real.
            # Duration do FUNDO: soma das contribuicoes sobre o PL. Caixa
            # contribui zero. A media ENTRE OS PAPEIS diria que um fundo com 88%
            # em caixa carrega a duration integral do unico papel que tem.
            w = sum(abs(p.market_value) for p in com)
            avg = sum(effective_rate_duration(p, cov.get(p.instrument_code or ""))
                      * abs(p.market_value) for p in com) / a.nav
            lo, hi = r.duration_band
            nota = f"duration de TAXA pos-hedge, contribuicao sobre o PL ({w / a.nav:.0%} investido)"
            if sem:
                nota += f"; {len(sem)} bond(s) sem duration"
            if avg > hi:
                out.append(Finding(rule="risk.duration_band", subject="carteira",
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   observed=avg, limit=hi, note=f"acima da banda. {nota}"))
            elif avg < lo:
                out.append(Finding(rule="risk.duration_band", subject="carteira",
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   observed=avg, limit=lo, note=f"abaixo da banda. {nota}"))
            else:
                out.append(Finding(rule="risk.duration_band", subject="carteira",
                                   scope=Scope.SNAPSHOT, verdict=Verdict.PASS,
                                   observed=avg, limit=hi, note=nota))

    # O DAP zera a duration de taxa e nao encosta na de spread. Se o spread da
    # classe abrir 100 bps, um book com 3 anos de spread duration perde ~3% --
    # num fundo que se descreve como "duration zero".
    if r.max_spread_duration is not None:
        com = [p for p in a.risk_positions if p.spread_duration_years is not None]
        sem = [p for p in a.risk_positions
               if p.spread_duration_years is None and p.sec_type == "BOND"]
        if not com:
            out.append(_unchecked("risk.max_spread_duration", "carteira",
                                  Scope.SNAPSHOT, ["Position.spread_duration_years"],
                                  "sem spread duration, o unico risco de mercado que "
                                  "sobra num fundo CDI fica invisivel"))
        else:
            w = sum(abs(p.market_value) for p in com)
            avg = sum(p.spread_duration_years * abs(p.market_value) for p in com) / a.nav
            nota = "o hedge de DAP nao reduz esta duration"
            if sem:
                nota += f"; {len(sem)} bond(s) sem spread duration"
            out.append(_ceiling("risk.max_spread_duration", "carteira", avg,
                                r.max_spread_duration, soft, note=nota))

    if r.max_gross_leverage:
        out.append(_ceiling("risk.max_gross_leverage", "carteira", gross / a.nav,
                            r.max_gross_leverage, soft))

    if r.min_excess_liquidity is not None:
        if a.excess_liquidity is None:
            out.append(_unchecked("risk.min_excess_liquidity", "carteira",
                                  Scope.SNAPSHOT, ["excess_liquidity"],
                                  "conta margeada sem colchao informado"))
        else:
            obs = a.excess_liquidity / a.nav
            v = Verdict.BREACH if obs < r.min_excess_liquidity else Verdict.PASS
            out.append(Finding(rule="risk.min_excess_liquidity", subject="carteira",
                               scope=Scope.SNAPSHOT, verdict=v, observed=obs,
                               limit=r.min_excess_liquidity))

    if r.min_cash is not None:
        obs = a.cash / a.nav
        v = Verdict.BREACH if obs < r.min_cash else Verdict.PASS
        out.append(Finding(rule="risk.min_cash", subject="carteira",
                           scope=Scope.SNAPSHOT, verdict=v, observed=obs,
                           limit=r.min_cash))
    return out


def _tax(a: PortfolioAssessment) -> list[Finding]:
    """Fracoes sobre o PL, como todo limite de mandato."""
    t = a.mandate.tax
    gross = a.nav
    bonds = [p for p in a.risk_positions if p.sec_type == "BOND"]
    if not bonds:
        return []
    out: list[Finding] = []

    # `None` nao e `False`. Um papel de enquadramento desconhecido nao pode ser
    # tratado como nao-incentivado em silencio: o limite passaria ou falharia
    # por um fato que ninguem verificou. A ignorancia aparece SEMPRE.
    unknown = [p for p in bonds if p.incentivada_12431 is None]
    if unknown:
        out.append(Finding(
            rule="tax.incentivada_desconhecida", subject="carteira",
            scope=Scope.SNAPSHOT, verdict=Verdict.NOT_CHECKABLE,
            observed=sum(abs(p.market_value) for p in unknown) / gross,
            missing=["Instrument.incentivada_12431"],
            contributors=sorted({p.issuer_name for p in unknown}),
            note="enquadramento na Lei 12.431 nao estabelecido; muda o retorno liquido"))

    if t.min_incentivada_share is not None:
        inc = sum(abs(p.market_value) for p in bonds if p.incentivada_12431)
        share = inc / gross
        if share >= t.min_incentivada_share:
            out.append(Finding(rule="tax.min_incentivada_share", subject="carteira",
                               scope=Scope.SNAPSHOT, verdict=Verdict.PASS,
                               observed=share, limit=t.min_incentivada_share))
        else:
            teto = share + sum(abs(p.market_value) for p in unknown) / gross
            nota = ""
            if unknown and teto >= t.min_incentivada_share:
                nota = (f"pode cumprir ({teto:.0%}) se os papeis de enquadramento "
                        f"desconhecido forem incentivados. Confirme antes de agir.")
            out.append(Finding(rule="tax.min_incentivada_share", subject="carteira",
                               scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                               observed=share, limit=t.min_incentivada_share,
                               contributors=sorted({p.issuer_name for p in unknown}),
                               note=nota))
    return out


def _strategy(a: PortfolioAssessment) -> list[Finding]:
    """Onde 'delta-hedgeado' deixa de ser rotulo e vira conta."""
    m: Mandate = a.mandate
    inv = m.invariants
    out: list[Finding] = []
    derivativos = [p for p in a.positions if p.sec_type in ("OPT", "FUT")]

    def _greek(name: str) -> tuple[float, list[str]] | None:
        """Soma a grega, ou devolve None nomeando quem nao a tem.

        Somar as gregas conhecidas e ignorar as ausentes daria um delta liquido
        plausivel e falso. Se uma perna nao informa delta, o delta do book e
        desconhecido -- nao e a soma das outras.
        """
        falta = [p.instrument_code or p.issuer_name for p in a.positions
                 if getattr(p, name) is None and (p.sec_type in ("OPT", "FUT")
                                                  or (name == "delta" and p.sec_type == "STK"))]
        if falta:
            return None
        return sum(getattr(p, name) or 0.0 for p in a.positions), []

    if inv.net_delta_band is not None:
        got = _greek("delta")
        if got is None:
            out.append(_unchecked("strategy.net_delta_band", "carteira",
                                  Scope.SNAPSHOT, ["Position.delta"],
                                  "alguma perna nao informa delta; o delta do "
                                  "book e desconhecido, nao a soma das outras"))
        else:
            d = got[0] / a.nav
            lo, hi = inv.net_delta_band
            v = Verdict.PASS if lo <= d <= hi else Verdict.BREACH
            # O numero vive em `observed`. Reescreve-lo na nota criaria duas
            # formatacoes do mesmo valor -- e a do f-string usa ponto decimal,
            # enquanto o parecer usa virgula.
            nota = "" if v is Verdict.PASS else (
                "delta liquido fora da banda: o book nao esta hedgeado, "
                "esta direcional")
            out.append(Finding(rule="strategy.net_delta_band", subject="carteira",
                               scope=Scope.SNAPSHOT, verdict=v, observed=d,
                               limit=hi, note=nota))

    if inv.min_vega is not None or inv.max_vega is not None:
        got = _greek("vega")
        if got is None:
            out.append(_unchecked("strategy.vega", "carteira", Scope.SNAPSHOT,
                                  ["Position.vega"]))
        else:
            vg = got[0]
            if inv.min_vega is not None and vg < inv.min_vega:
                out.append(Finding(rule="strategy.min_vega", subject="carteira",
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   observed=vg, limit=inv.min_vega,
                                   note="vega abaixo do minimo: o book nao esta "
                                        "comprado em volatilidade"))
            elif inv.max_vega is not None and vg > inv.max_vega:
                out.append(Finding(rule="strategy.max_vega", subject="carteira",
                                   scope=Scope.SNAPSHOT, verdict=Verdict.BREACH,
                                   observed=vg, limit=inv.max_vega))
            else:
                out.append(Finding(rule="strategy.vega", subject="carteira",
                                   scope=Scope.SNAPSHOT, verdict=Verdict.PASS,
                                   observed=vg,
                                   limit=inv.min_vega if inv.min_vega is not None
                                   else inv.max_vega))

    if inv.max_theta_burn is not None:
        got = _greek("theta")
        if got is None:
            out.append(_unchecked("strategy.max_theta_burn", "carteira",
                                  Scope.SNAPSHOT, ["Position.theta"]))
        else:
            burn = -got[0] / a.nav       # theta negativo = sangra
            out.append(_ceiling("strategy.max_theta_burn", "carteira", burn,
                                inv.max_theta_burn, m.governance.soft_margin))

    if m.strategy is StrategyKind.LONG_VOL_DELTA_HEDGED and not derivativos:
        out.append(Finding(rule="strategy.consistency", subject="carteira",
                           scope=Scope.JUDGMENT, verdict=Verdict.BREACH,
                           note="mandato long vol sem nenhum derivativo no book"))
    return out


# --------------------------------------------------------------------------
# Fase 2, escopo SERIES
# --------------------------------------------------------------------------

def _annualized(returns: list[float]) -> float:
    if not returns:
        return 0.0
    return sum(returns) / len(returns) * TRADING_DAYS


def _stdev(xs: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mu = sum(xs) / n
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / (n - 1))


def max_drawdown(returns: list[float]) -> float:
    """Fracao positiva. Sobre a curva composta, nao sobre a soma."""
    peak, nav, mdd = 1.0, 1.0, 0.0
    for r in returns:
        nav *= (1 + r)
        peak = max(peak, nav)
        mdd = max(mdd, 1 - nav / peak)
    return mdd


def _series(a: PortfolioAssessment) -> list[Finding]:
    """Tudo aqui exige historico. Sem ele, NOT_CHECKABLE -- nunca 'cumpre'."""
    m, s = a.mandate, a.nav_series
    out: list[Finding] = []
    bm = m.benchmark

    quer_bench = bm and any(x is not None for x in
                            (bm.excess_return_target_bps, bm.tracking_error_max_bps,
                             bm.min_information_ratio))
    quer_dd = m.drawdown.max_drawdown is not None or m.drawdown.target_vol_annual is not None

    if not (quer_bench or quer_dd):
        return out

    if s is None:
        for rule in (["benchmark.excess_return", "benchmark.tracking_error",
                      "benchmark.information_ratio"] if quer_bench else []):
            out.append(_unchecked(rule, bm.id, Scope.SERIES, ["NavSeries"]))
        if quer_dd:
            out.append(_unchecked("drawdown.max_drawdown", "carteira",
                                  Scope.SERIES, ["NavSeries"]))
        return out

    if quer_dd and m.drawdown.max_drawdown is not None:
        out.append(_ceiling("drawdown.max_drawdown", "carteira",
                            max_drawdown(s.portfolio_returns), m.drawdown.max_drawdown,
                            m.governance.soft_margin, scope=Scope.SERIES))
    if quer_dd and m.drawdown.target_vol_annual is not None:
        vol = _stdev(s.portfolio_returns) * math.sqrt(TRADING_DAYS)
        out.append(_ceiling("drawdown.target_vol_annual", "carteira", vol,
                            m.drawdown.target_vol_annual, m.governance.soft_margin,
                            scope=Scope.SERIES))

    if not quer_bench:
        return out
    if s.benchmark_returns is None:
        for rule in ("benchmark.excess_return", "benchmark.tracking_error",
                     "benchmark.information_ratio"):
            out.append(_unchecked(rule, bm.id, Scope.SERIES,
                                  ["NavSeries.benchmark_returns"]))
        return out

    excess = [p - b for p, b in zip(s.portfolio_returns, s.benchmark_returns)]
    alpha_bps = _annualized(excess) * 1e4
    te_bps = _stdev(excess) * math.sqrt(TRADING_DAYS) * 1e4

    if bm.excess_return_target_bps is not None:
        v = Verdict.PASS if alpha_bps >= bm.excess_return_target_bps else Verdict.BREACH
        out.append(Finding(rule="benchmark.excess_return", subject=bm.id,
                           scope=Scope.SERIES, verdict=v, observed=alpha_bps,
                           limit=bm.excess_return_target_bps,
                           note=f"excesso anualizado sobre {len(excess)} dias "
                                f"(janela pedida: {bm.window_days})"))
    if bm.tracking_error_max_bps is not None:
        out.append(_ceiling("benchmark.tracking_error", bm.id, te_bps,
                            bm.tracking_error_max_bps, m.governance.soft_margin,
                            scope=Scope.SERIES))
    if bm.min_information_ratio is not None:
        if te_bps == 0:
            out.append(_unchecked("benchmark.information_ratio", bm.id, Scope.SERIES,
                                  ["tracking error > 0"],
                                  "TE nulo: IR indefinido"))
        else:
            ir = alpha_bps / te_bps
            v = Verdict.PASS if ir >= bm.min_information_ratio else Verdict.BREACH
            out.append(Finding(rule="benchmark.information_ratio", subject=bm.id,
                               scope=Scope.SERIES, verdict=v, observed=ir,
                               limit=bm.min_information_ratio))
    return out


# --------------------------------------------------------------------------
# Violacao ativa x passiva
# --------------------------------------------------------------------------

def _classify_breaches(a: PortfolioAssessment, findings: list[Finding]) -> list[Finding]:
    """Uma violacao PASSIVA (o mercado mexeu) tem prazo de cura. Uma ATIVA
    (voce comprou e estourou) e proibida. So se distingue com o retrato anterior.
    """
    breaches = [f for f in findings if f.verdict is Verdict.BREACH]
    if not breaches:
        return findings
    if a.previous_positions is None:
        aviso = Finding(
            rule="governance.breach_origin", subject="carteira", scope=Scope.SNAPSHOT,
            verdict=Verdict.NOT_CHECKABLE, missing=["previous_positions"],
            note=f"{len(breaches)} violacao(oes): sem o retrato anterior nao se "
                 f"distingue violacao passiva (prazo de cura de "
                 f"{a.mandate.governance.cure_days} dias) de ativa (vedada)")
        return [*findings, aviso]

    antes = {(p.issuer_key, p.instrument_code) for p in a.previous_positions}
    agora = {(p.issuer_key, p.instrument_code) for p in a.positions}
    novas = agora - antes
    origem = ("ativa: houve compra desde o retrato anterior" if novas
              else "passiva: nenhuma posicao nova; prazo de cura aplicavel")
    return [*findings, Finding(rule="governance.breach_origin", subject="carteira",
                               scope=Scope.SNAPSHOT,
                               verdict=Verdict.BREACH if novas else Verdict.WARN,
                               contributors=sorted(c or "?" for _, c in novas),
                               note=origem)]


# --------------------------------------------------------------------------
# Orquestracao
# --------------------------------------------------------------------------

_ORDER = {Verdict.BREACH: 0, Verdict.NOT_CHECKABLE: 1, Verdict.WARN: 2, Verdict.PASS: 3}


def check_mandate(a: PortfolioAssessment) -> list[Finding]:
    fs = [*_universe(a), *_concentration(a), *_risk(a), *_tax(a),
          *_strategy(a), *_series(a)]
    fs = _classify_breaches(a, fs)
    return sorted(fs, key=lambda f: (_ORDER[f.verdict], f.rule, f.subject))


def evaluate(a: PortfolioAssessment) -> PortfolioAssessment:
    """Preenche as duas fases. O agente entrega o objeto sem elas."""
    return a.model_copy(update={
        "risk_units": risk_units(a),
        "factor_exposures": factor_exposures(a),
        "findings": check_mandate(a),
    })
