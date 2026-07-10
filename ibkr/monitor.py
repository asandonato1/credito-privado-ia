"""Monitor de portfolio em tempo real (read-only).

Regime STREAMING. Assina reqPnLSingle por posicao: o TWS empurra P&L a cada
tick, sem polling. reqAccountUpdates so reemite a cada ~3 min, entao NAO e
fonte de tempo real -- serve para marcacao a mercado e para o ledger de caixa.

Tres coisas que este monitor faz e um resumo ingenuo nao faz:

1. Usa marketValue da IBKR, nunca qty * price. Bonds tem multiplicador 10
   (cotados em % do par, face 1.000) e opcoes 100. qty * price da valor errado.
2. Converte tudo para a moeda base pelo ledger ($LEDGER-ExchangeRate), de graca,
   sem assinar dados de FX.
3. Mede exposicao cambial somando POSICOES + SALDO DE CAIXA na moeda. Comprar
   ativo em BRL com reais emprestados e cambialmente neutro; a lista de posicoes
   sozinha mostraria risco que nao existe.

Uso:  python ibkr/monitor.py [--seconds 60]
"""

from __future__ import annotations

import argparse
import ctypes
import logging
import os
import re
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

from ib_async import IB

HOST, PORT, CLIENT_ID = "127.0.0.1", 7497, 20  # 11=probe, 12=snapshot, 20=monitor

LOG_FILE = Path(__file__).with_suffix(".log")

# --------------------------------------------------------------------------
# Terminal
# --------------------------------------------------------------------------

CSI = "\033["
HOME = f"{CSI}H"          # cursor para (1,1)
CLEAR_LINE = f"{CSI}K"    # apaga da coluna atual ate o fim da linha
CLEAR_DOWN = f"{CSI}J"    # apaga da linha atual ate o fim da tela
CLEAR_ALL = f"{CSI}2J"
HIDE_CURSOR = f"{CSI}?25l"
SHOW_CURSOR = f"{CSI}?25h"
ALT_ON = f"{CSI}?1049h"   # buffer alternativo: tela propria, sem scrollback
ALT_OFF = f"{CSI}?1049l"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# Variaveis que denunciam um terminal que fala ANSI mesmo quando a API do
# console do Windows nao o reconhece.
_ANSI_ENV = ("WT_SESSION", "TERM_PROGRAM", "ConEmuANSI", "MSYSTEM")


def enable_vt() -> bool:
    """Ha ANSI nesta saida?

    Duas fontes, e a segunda foi o bug. `SetConsoleMode` liga o suporte a ANSI
    no conhost do Windows. Mas sob Git Bash / mintty o stdout e um PTY, nao um
    console: `GetConsoleMode` FALHA, e concluir dai 'nao ha ANSI' e o oposto da
    verdade -- o mintty entende ANSI nativamente. A conclusao errada levava ao
    fallback `os.system("cls")`, que e um builtin do cmd.exe e nao limpa a tela
    de um pty. Por isso os quadros se empilhavam.
    """
    if os.name != "nt":
        return True

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(-11)          # STD_OUTPUT_HANDLE
    mode = ctypes.c_ulong()
    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))

    # Nao e um console do Windows. Pode ser um pty que fala ANSI, ou um arquivo.
    if os.environ.get("TERM", "") not in ("", "dumb"):
        return True
    return any(os.environ.get(v) for v in _ANSI_ENV)


def visible_len(s: str) -> int:
    """Comprimento impresso: sequencias ANSI ocupam bytes, nao colunas."""
    return len(ANSI_RE.sub("", s))


def clip(line: str, width: int) -> str:
    """Corta preservando as sequencias ANSI ja emitidas.

    Uma linha mais larga que a janela QUEBRA e consome duas linhas. Some as
    quebras de todas as linhas e o quadro fica mais alto que a tela: escrever
    rola o terminal, e o \\033[H do quadro seguinte aterrissa no lugar errado,
    deixando a copia anterior visivel acima. Cortar e o que impede o empilhamento.
    """
    if visible_len(line) <= width:
        return line
    out, shown = [], 0
    i = 0
    while i < len(line) and shown < width:
        if m := ANSI_RE.match(line, i):
            out.append(m.group())      # escapes nao ocupam coluna
            i = m.end()
            continue
        out.append(line[i])
        shown += 1
        i += 1
    return "".join(out) + "\033[0m"


def make_painter(vt: bool, interactive: bool | None = None):
    """Devolve paint(lines). Repinta o quadro inteiro numa unica escrita.

    Por que nao `cls` a cada frame: `cls` apaga, o terminal mostra o vazio, e so
    entao o texto novo chega -- e isso pisca. Aqui o cursor volta para o topo,
    cada linha e reescrita com CLEAR_LINE (apaga o resto da anterior, que podia
    ser mais longa), e CLEAR_DOWN no fim remove sobras de um quadro maior.

    `interactive` e parametro, e nao `sys.stdout.isatty()` lido aqui dentro,
    para que o comportamento seja testavel sem um terminal.
    """
    if interactive is None:
        interactive = sys.stdout.isatty()

    if not interactive:
        # Saida redirecionada (arquivo, pipe). Limpar a tela nao faz sentido.
        def paint(lines: list[str]) -> None:
            sys.stdout.write("\n".join(lines) + "\n\n")
            sys.stdout.flush()
        return paint

    if vt:
        def paint(lines: list[str]) -> None:
            cols, rows = shutil.get_terminal_size(fallback=(100, 30))
            # Uma linha a menos: escrever na ultima coluna da ultima linha
            # forca o scroll em muitos terminais.
            visible = [clip(l, cols - 1) for l in lines[: rows - 1]]
            if len(lines) > rows - 1:
                visible[-1] = clip(f"  ... (+{len(lines) - rows + 1} linhas; "
                                   f"amplie a janela)", cols - 1)
            buf = HOME + "\n".join(l + CLEAR_LINE for l in visible) + "\n" + CLEAR_DOWN
            sys.stdout.write(buf)
            sys.stdout.flush()
        return paint

    # Sem ANSI de verdade (conhost antigo com SetConsoleMode negado).
    def paint(lines: list[str]) -> None:
        os.system("cls" if os.name == "nt" else "clear")
        sys.stdout.write("\n".join(ANSI_RE.sub("", l) for l in lines) + "\n")
        sys.stdout.flush()
    return paint


def quiet_ib_logs() -> None:
    """O ib_async escreve no logging raiz. Cada aviso ('market data not
    subscribed', reconexao) cai no terminal DEPOIS do clear e suja o quadro.
    Sem silenciar: redireciona para arquivo, onde continua auditavel.
    """
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    root.addHandler(fh)
    root.setLevel(logging.INFO)

# Alertas. Fracoes do NetLiquidation.
MAX_GROSS_EXPOSURE = 1.5   # alavancagem bruta
MAX_SINGLE_POSITION = 0.25  # concentracao em um conId
MIN_EXCESS_LIQUIDITY = 0.10  # colchao antes da chamada de margem
MAX_DAILY_LOSS = -0.02      # perda diaria


def fx_rates(ib: IB, account: str) -> dict[str, float]:
    """Taxas de conversao para a moeda base, direto do ledger da conta."""
    rates = {}
    for v in ib.accountValues(account):
        if v.tag == "$LEDGER-ExchangeRate" and v.currency != "BASE":
            rates[v.currency] = float(v.value)
    return rates


def cash_by_currency(ib: IB, account: str) -> dict[str, float]:
    return {
        v.currency: float(v.value)
        for v in ib.accountValues(account)
        if v.tag == "$LEDGER-TotalCashBalance" and v.currency != "BASE"
    }


def account_floats(ib: IB, account: str, tags: set[str]) -> dict[str, float]:
    out = {}
    for v in ib.accountValues(account):
        if v.tag in tags and v.currency in ("BASE", "USD", ""):
            out[v.tag] = float(v.value)
    return out


def frame(ib: IB, account: str, pnl_single: dict[int, object]) -> list[str]:
    """Monta o quadro como lista de linhas. Nao imprime: quem imprime e o
    painter, numa escrita so. Separar as duas coisas e o que elimina o flicker
    e permite testar o conteudo sem terminal."""
    fx = fx_rates(ib, account)
    fx["BASE"] = 1.0
    items = ib.portfolio(account)

    acct = account_floats(
        ib, account, {"NetLiquidation", "ExcessLiquidity", "MaintMarginReq"}
    )
    netliq = acct.get("NetLiquidation", 0.0) or 1.0

    rows = []
    gross = 0.0
    net = 0.0
    ccy_exposure: dict[str, float] = defaultdict(float)

    for it in items:
        ccy = it.contract.currency
        rate = fx.get(ccy, 1.0)
        # marketValue vem na moeda local do contrato, ja com multiplicador.
        val_base = it.marketValue * rate
        gross += abs(val_base)
        net += val_base
        ccy_exposure[ccy] += it.marketValue

        ps = pnl_single.get(it.contract.conId)
        daily = getattr(ps, "dailyPnL", None) if ps else None
        rows.append((it, val_base, daily))

    # Exposicao cambial real = posicoes + caixa, na moeda; depois converte.
    for ccy, bal in cash_by_currency(ib, account).items():
        ccy_exposure[ccy] += bal

    rows.sort(key=lambda r: -abs(r[1]))

    L: list[str] = []
    L.append(f"  {time.strftime('%H:%M:%S')}   conta {account}   base USD")
    L.append(f"  NetLiq {netliq:>14,.2f}   ExcessLiq "
             f"{acct.get('ExcessLiquidity', 0):>12,.2f}   "
             f"MaintMargin {acct.get('MaintMarginReq', 0):>11,.2f}")

    L.append("")
    L.append(f"  {'ativo':<9}{'tipo':<6}{'moeda':<6}{'qty':>11}"
             f"{'valor (base)':>16}{'% netliq':>10}{'P&L dia':>12}")
    L.append("  " + "-" * 70)
    for it, val_base, daily in rows:
        d = f"{daily:>12,.2f}" if isinstance(daily, float) else f"{'--':>12}"
        L.append(f"  {it.contract.symbol:<9}{it.contract.secType:<6}"
                 f"{it.contract.currency:<6}{it.position:>11,.0f}"
                 f"{val_base:>16,.2f}{val_base / netliq:>9.1%}{d}")

    L.append("")
    L.append(f"  exposicao bruta {gross:>14,.2f}  ({gross / netliq:.1%} do netliq)")
    L.append(f"  exposicao liq.  {net:>14,.2f}  ({net / netliq:.1%} do netliq)")

    L.append("")
    L.append("  exposicao por moeda (posicoes + caixa, na moeda local):")
    for ccy, amt in sorted(ccy_exposure.items(), key=lambda x: -abs(x[1] * fx.get(x[0], 1))):
        base = amt * fx.get(ccy, 1.0)
        L.append(f"    {ccy:<5}{amt:>16,.2f}  ->{base:>14,.2f} base  ({base / netliq:>6.1%})")

    alerts = []
    if gross / netliq > MAX_GROSS_EXPOSURE:
        alerts.append(f"exposicao bruta {gross / netliq:.1%} > {MAX_GROSS_EXPOSURE:.0%}")
    for it, val_base, _ in rows:
        if abs(val_base) / netliq > MAX_SINGLE_POSITION:
            alerts.append(
                f"concentracao {it.contract.symbol} {abs(val_base) / netliq:.1%}"
                f" > {MAX_SINGLE_POSITION:.0%}"
            )
    if acct.get("ExcessLiquidity", 0) / netliq < MIN_EXCESS_LIQUIDITY:
        alerts.append("excess liquidity abaixo do minimo")

    if alerts:
        L.append("")
        L.append("  \033[33mALERTAS\033[0m")
        L.extend(f"    ! {a}" for a in alerts)

    if LOG_FILE.exists() and LOG_FILE.stat().st_size:
        L.append("")
        L.append(f"  \033[90mavisos da API em {LOG_FILE.name}\033[0m")
    return L


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=0, help="0 = roda ate Ctrl+C")
    ap.add_argument("--once", action="store_true", help="um quadro e sai (sem clear)")
    args = ap.parse_args()

    quiet_ib_logs()
    vt = enable_vt()
    interactive = sys.stdout.isatty()
    paint = make_painter(vt, interactive)
    vt = vt and interactive

    ib = IB()
    ib.connect(HOST, PORT, clientId=CLIENT_ID, timeout=10, readonly=True)

    # 3 = delayed. Conta paper herda as assinaturas da conta real; sem
    # assinatura, dados em tempo real voltam vazios SEM erro.
    ib.reqMarketDataType(3)

    account = ib.managedAccounts()[0]

    # Uma assinatura de P&L por posicao. O objeto retornado e mutado in-place
    # pelo TWS a cada tick -- por isso guardamos a referencia.
    pnl_single: dict[int, object] = {}
    for pos in ib.positions(account):
        conid = pos.contract.conId
        pnl_single[conid] = ib.reqPnLSingle(account, "", conid)

    dirty = True

    def on_tick(_=None) -> None:
        nonlocal dirty
        dirty = True

    ib.pnlSingleEvent += on_tick
    ib.pnlEvent += on_tick
    ib.positionEvent += on_tick

    if args.once:
        ib.sleep(1.0)  # deixa o primeiro lote de P&L chegar
        try:
            print("\n".join(frame(ib, account, pnl_single)))
        finally:
            for conid in pnl_single:
                ib.cancelPnLSingle(account, "", conid)
            ib.disconnect()
        return

    deadline = time.time() + args.seconds if args.seconds else float("inf")
    last = 0.0

    # Buffer alternativo: o monitor ganha uma tela propria e, ao sair, o
    # terminal volta exatamente como estava. Sem isto, o historico do shell
    # fica soterrado por dezenas de quadros.
    if vt:
        sys.stdout.write(ALT_ON + CLEAR_ALL + HOME + HIDE_CURSOR)
        sys.stdout.flush()
    try:
        while time.time() < deadline:
            ib.sleep(0.25)  # roda o loop de eventos do asyncio
            if dirty and time.time() - last > 1.0:  # throttle de repintura
                paint(frame(ib, account, pnl_single))
                dirty, last = False, time.time()
    except KeyboardInterrupt:
        pass
    finally:
        # Restaurar o terminal e a PRIMEIRA coisa. Se `frame()` levantasse aqui,
        # o shell ficaria preso no buffer alternativo e sem cursor.
        if vt:
            sys.stdout.write(SHOW_CURSOR + ALT_OFF)
            sys.stdout.flush()
        try:
            ultimo = frame(ib, account, pnl_single) if ib.isConnected() else []
        except Exception:                      # noqa: BLE001 - saida nao pode falhar
            ultimo = []
        for conid in pnl_single:
            ib.cancelPnLSingle(account, "", conid)
        ib.disconnect()
        # O ultimo quadro morreu junto com o buffer alternativo. Reimprime no
        # terminal normal: quem para o monitor quer ver onde parou.
        if ultimo:
            print("\n".join(ultimo if vt else [ANSI_RE.sub("", l) for l in ultimo]))
        if not vt:
            print("\n(terminal sem ANSI: usando `cls`. O Windows Terminal ou o "
                  "Git Bash evitam o piscar.)")


if __name__ == "__main__":
    main()
