"""Snapshot do portfolio: contas, caixa, posicoes e P&L do dia.

Regime SNAPSHOT: pede, recebe uma vez, desconecta. Serve de base para
reconciliacao e para o estado inicial do monitor em tempo real.

Uso:  python ibkr/snapshot.py
"""

from ib_async import IB

# Um clientId fixo por script. O TWS aceita 32 canais simultaneos e recusa
# conexao em canal ocupado. Registro: 11=probe, 12=snapshot, 20=monitor.
HOST, PORT, CLIENT_ID = "127.0.0.1", 7497, 12

# Tags de account summary que importam para risco. A lista completa e longa;
# estas sao as que respondem "quanto tenho, quanto posso perder, quanto sobra".
RISK_TAGS = ",".join([
    "NetLiquidation",     # patrimonio liquido da conta
    "TotalCashValue",
    "GrossPositionValue",  # exposicao bruta (soma dos |valores de mercado|)
    "MaintMarginReq",      # margem de manutencao exigida
    "ExcessLiquidity",     # colchao antes da chamada de margem
    "AvailableFunds",
    "BuyingPower",
])


def main() -> None:
    ib = IB()
    ib.connect(HOST, PORT, clientId=CLIENT_ID, timeout=10, readonly=True)

    accounts = ib.managedAccounts()
    print(f"contas gerenciadas: {accounts}")
    account = accounts[0]

    print(f"\n--- resumo de risco ({account}) ---")
    summary = ib.accountSummary(account)
    wanted = set(RISK_TAGS.split(","))
    for av in summary:
        if av.tag in wanted:
            print(f"  {av.tag:<20} {av.value:>18} {av.currency}")

    # positions() = quantidade e preco medio. Nao traz preco de mercado.
    positions = ib.positions(account)
    print(f"\n--- posicoes ({len(positions)}) ---")
    for p in positions:
        c = p.contract
        print(
            f"  {c.symbol:<8} {c.secType:<5} {c.currency:<4} "
            f"conId={c.conId:<12} qty={p.position:>12,.2f} "
            f"avgCost={p.avgCost:>12,.4f}"
        )

    # portfolio() = o mesmo, MAIS preco de mercado, valor e P&L nao realizado.
    # connect() ja assina as atualizacoes de conta; chamar ib.reqAccountUpdates()
    # de novo TRAVA, pois o wrapper espera um accountDownloadEnd que o TWS nao
    # reemite para conta ja assinada.
    items = ib.portfolio(account)
    print(f"\n--- portfolio com marcacao a mercado ({len(items)}) ---")
    for it in items:
        print(
            f"  {it.contract.symbol:<8} qty={it.position:>10,.2f} "
            f"mkt={it.marketPrice:>10,.4f} val={it.marketValue:>14,.2f} "
            f"unrlzd={it.unrealizedPNL:>12,.2f} rlzd={it.realizedPNL:>10,.2f}"
        )

    # reqPnL e STREAMING: o primeiro retorno vem vazio (nan) ate o TWS
    # empurrar o primeiro update. Por isso o sleep antes de ler.
    pnl = ib.reqPnL(account)
    ib.sleep(3)
    print(
        f"\n--- P&L do dia ---\n"
        f"  diario={pnl.dailyPnL}  naoRealizado={pnl.unrealizedPnL}  "
        f"realizado={pnl.realizedPnL}"
    )

    ib.disconnect()


if __name__ == "__main__":
    main()
