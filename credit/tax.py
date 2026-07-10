"""Equivalencia tributaria de debentures incentivadas (Lei 12.431).

Por que isto e um modulo e nao uma conta de cabeca.

O spread de uma incentivada NAO e comparavel ao de um titulo tributado. A 22a
emissao da ISA saiu a IPCA+6,46%, que e 87 bps ABAIXO da NTN-B 40. Lido como
spread, parece caro. Lido liquido de imposto para PF, e outra coisa.

E ha uma armadilha que quase todo mundo pisa: **o IR incide sobre o retorno
NOMINAL**, que inclui a variacao do IPCA -- nao sobre a taxa real. Fazer o
gross-up dividindo a taxa real por (1 - IR) SUBESTIMA a vantagem da isenta,
e tanto mais quanto maior a inflacao. A conta certa passa pelo nominal.

Tratamento tributario (renda fixa, pessoa fisica):
  - Titulo tributado (NTN-B, CDB, debenture comum): tabela regressiva,
    15% acima de 720 dias.
  - Debenture incentivada de infraestrutura (Lei 12.431, art. 2): ISENTA
    para PF. Para PJ a aliquota e reduzida (15%), o que estreita muito a
    vantagem -- confirme com assessoria tributaria antes de decidir por PJ.
"""

from __future__ import annotations

from dataclasses import dataclass

IR_PF_INCENTIVADA = 0.0
IR_PJ_INCENTIVADA = 0.15   # confirmar; nao e o mesmo tratamento da PF


def ir_pf_regressive(days: int) -> float:
    """Tabela regressiva do IR sobre renda fixa, para PF."""
    if days <= 180:
        return 0.225
    if days <= 360:
        return 0.20
    if days <= 720:
        return 0.175
    return 0.15


def net_real_after_tax(real_rate: float, inflation: float, ir: float) -> float:
    """Taxa real liquida, tributando o retorno NOMINAL.

    nominal = (1+real)(1+inflacao) - 1
    liquido_nominal = nominal * (1 - ir)          [IR sobre o rendimento]
    liquido_real = (1 + liquido_nominal)/(1+inflacao) - 1

    Com ir=0 devolve a propria taxa real: a isenta nao sofre corrosao.
    """
    nominal = (1 + real_rate) * (1 + inflation) - 1
    net_nominal = nominal * (1 - ir)
    return (1 + net_nominal) / (1 + inflation) - 1


def naive_gross_up(real_rate: float, ir: float) -> float:
    """O que a maioria faz: real / (1 - IR). Errado, e para menos.

    Existe aqui para quantificar o proprio erro (ver `compare`).
    """
    return real_rate / (1 - ir)


@dataclass(frozen=True)
class Comparison:
    exempt_real: float
    benchmark_real: float
    inflation: float
    ir: float

    @property
    def benchmark_net_real(self) -> float:
        return net_real_after_tax(self.benchmark_real, self.inflation, self.ir)

    @property
    def pickup_bps(self) -> float:
        """Ganho da isenta sobre o benchmark, em taxa real liquida."""
        return (self.exempt_real - self.benchmark_net_real) * 1e4

    @property
    def naive_pickup_bps(self) -> float:
        """O mesmo ganho, pela conta ingenua sobre a taxa real."""
        return (self.exempt_real - self.benchmark_real * (1 - self.ir)) * 1e4

    @property
    def breakeven_benchmark_real(self) -> float:
        """Taxa real bruta que o benchmark precisaria pagar para empatar."""
        infl = self.inflation
        target_nominal = (1 + self.exempt_real) * (1 + infl) - 1
        gross_nominal = target_nominal / (1 - self.ir)
        return (1 + gross_nominal) / (1 + infl) - 1

    @property
    def quoted_spread_bps(self) -> float:
        """O spread como o mercado o cota: bruto contra bruto."""
        return (self.exempt_real - self.benchmark_real) * 1e4


def compare(exempt_real: float, benchmark_real: float, inflation: float,
            ir: float = 0.15) -> Comparison:
    return Comparison(exempt_real, benchmark_real, inflation, ir)


def _demo() -> None:
    # ISA Energia, 22a emissao: IPCA + 6,46%, 15 anos, incentivada.
    # Release: spread de -87 bps sobre a NTN-B 40 -> NTN-B em 7,33% real.
    exempt, bench = 0.0646, 0.0733
    print("ISA Energia, 22a emissao (IPCA+6,46%, 15a, incentivada)")
    print(f"  NTN-B 40 de referencia: {bench:.2%} real bruto")
    print(f"  spread cotado: {compare(exempt, bench, 0.045).quoted_spread_bps:+.0f} bps\n")

    for infl in (0.03, 0.045, 0.06):
        c = compare(exempt, bench, infl, ir=0.15)
        print(f"  inflacao {infl:.1%}")
        print(f"    NTN-B liquida (IR sobre o nominal): {c.benchmark_net_real:.2%} real")
        print(f"    ganho da incentivada .............. {c.pickup_bps:+.0f} bps")
        print(f"    (conta ingenua diria ............. {c.naive_pickup_bps:+.0f} bps)")
        print(f"    NTN-B precisaria pagar ........... {c.breakeven_benchmark_real:.2%} "
              f"para empatar\n")

    print("Leitura: o -87 bps 'caro' inverte de sinal quando se tributa o retorno")
    print("nominal. E o erro da conta ingenua CRESCE com a inflacao -- justamente")
    print("quando a decisao entre indexado a IPCA e isento mais importa.")


if __name__ == "__main__":
    _demo()
