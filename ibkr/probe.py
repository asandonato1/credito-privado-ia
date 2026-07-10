"""Diagnostico de conectividade com a API do IBKR.

Distingue tres falhas que se parecem: porta fechada (API desabilitada no TWS),
porta aberta mas handshake recusado (clientId em uso / IP nao confiavel),
e porta errada (paper vs live).

Uso:  python ibkr/probe.py
"""

import socket

from ib_async import IB

HOST = "127.0.0.1"
CLIENT_ID = 11  # clientId 0 recebe as ordens manuais do TWS; nao use 0.

# (porta, o que roda nela)
CANDIDATES = [
    (7497, "TWS paper"),
    (7496, "TWS live"),
    (4002, "IB Gateway paper"),
    (4001, "IB Gateway live"),
]


def port_open(port: int, timeout: float = 1.0) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        return s.connect_ex((HOST, port)) == 0


def main() -> None:
    listening = [(p, label) for p, label in CANDIDATES if port_open(p)]

    if not listening:
        print("Nenhuma porta de API escutando em 127.0.0.1.")
        print("O TWS esta rodando, mas a API socket esta desabilitada.")
        print("Ative em: File > Global Configuration > API > Settings")
        print("  [x] Enable ActiveX and Socket Clients")
        print("  [x] Read-Only API   (mantenha marcado por enquanto)")
        return

    for port, label in listening:
        print(f"porta {port} ({label}): aberta -- tentando handshake")
        ib = IB()
        try:
            # readonly=True: o TWS rejeita qualquer ordem vinda desta conexao.
            ib.connect(HOST, port, clientId=CLIENT_ID, timeout=8, readonly=True)
        except Exception as exc:
            print(f"  handshake falhou: {type(exc).__name__}: {exc}")
            continue

        accounts = ib.managedAccounts()
        server_time = ib.reqCurrentTime()
        print(f"  conectado. contas={accounts} server_time={server_time}")
        print(f"  versao do servidor TWS: {ib.client.serverVersion()}")
        ib.disconnect()


if __name__ == "__main__":
    main()
