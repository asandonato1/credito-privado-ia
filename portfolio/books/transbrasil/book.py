"""Book do portfolio TransBrasil Energia — uma debenture CDI+.

ARQUITETURA: cada portfolio e uma pasta. Aqui vivem o mandato (`mandato.jsonc`),
este `book.py` com as posicoes, e o parecer que o gerador de relatorio deposita
(`parecer-transbrasil.tex`).

ESTADO: a analise de credito da TransBrasil AINDA NAO RODOU. A posicao entra com
o que o usuario afirmou -- debenture DI+ (CDI+), com as caracteristicas da TRPLA3
da CTEEP/ISA (transmissao, AAA(bra)) -- e com LACUNAS honestas onde a escritura
decide: spread duration, senioridade e enquadramento na 12.431 ficam em aberto,
como na propria TRPLA3. Quando o `credit-analyst-debentures` rodar sobre
`reports/TRANSBRASIL/`, ele confirma rating, carimba o CNPJ e preenche o resto.

Por que a duration de taxa entra como 0 e nao como lacuna: e propriedade da
INDEXACAO, nao da analise. Um papel CDI+ reseta a cada periodo, entao sua
duration de taxa e ~0 qualquer que seja o prazo -- diferente da spread duration,
que depende do vencimento e por isso permanece desconhecida.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from ...mandate_io import load_mandate
from ...schema import IssuerFactors, PortfolioAssessment, Position

# CNPJ ainda nao verificado (o earnings report nao o traz em texto). Chave por
# slug estavel ate a analise de credito carimbar o CNPJ, como manda o principio.
TRANSBRASIL = "slug:transbrasil-energia"

MANDATO_JSONC = Path(__file__).with_name("mandato.jsonc")


def build() -> PortfolioAssessment:
    positions = [
        # A debenture. DI+ (CDI+) afirmado pelo usuario; demais caracteristicas
        # por analogia a TRPLA3. `index="CDI"` => nao exige DAP (nao ha juro real
        # a hedgear), diferente da IPCA+ da ISA. spread_duration e senioridade
        # ficam None: sao o que a escritura decide, e a analise ainda nao rodou.
        Position(issuer_key=TRANSBRASIL, issuer_name="TransBrasil Energia",
                 instrument_code="TBE Deb. CDI+", sec_type="BOND",
                 market_value=5_000_000, currency="BRL",
                 index="CDI",
                 duration_years=0.0,            # taxa: propriedade do CDI+, nao da analise
                 spread_duration_years=None,    # lacuna: depende do prazo (escritura)
                 rating="AAA(bra)",             # PROVISORIO, por analogia a TRPLA3
                 incentivada_12431=None,        # a verificar
                 sector="transmissao", subordinated=None),
    ]

    tags = [
        IssuerFactors(
            issuer_key=TRANSBRASIL,
            factor_ids=["TRANSMISSAO_RAP"],
            rationale=("Transmissora de energia eletrica com receita de RAP contratada "
                       "(TransBrasil Energia S.A., 4T25). Fator definitorio da classe; o "
                       "conjunto completo (RBSE/TCU, risco de atraso de obra) depende da "
                       "analise de credito, que ainda nao rodou."),
        ),
    ]

    return PortfolioAssessment(
        as_of=date(2026, 7, 10),
        nav=5_000_000,
        mandate=load_mandate(MANDATO_JSONC),
        positions=positions,
        issuer_factors=tags,
        thesis=("Portfolio de nome unico: capturar o spread de uma AAA de transmissao "
                "em CDI+, sem risco de juro (o CDI+ zera a duration de taxa) e sem risco "
                "de juro real (nao ha IPCA a hedgear). O que se corre e a duration de "
                "spread, ainda por medir, e o risco de credito do emissor."),
        bear_case=("A tese assume que a debenture e AAA e CDI+ como a TRPLA3, mas a "
                   "analise de credito nao rodou: rating, senioridade e prazo estao por "
                   "confirmar. Um portfolio de nome unico nao tem para onde diversificar "
                   "se o credito surpreender."),
        rebalance=["rodar o credit-analyst-debentures sobre reports/TRANSBRASIL/ para "
                   "confirmar rating, prazo (spread duration), senioridade e 12.431",
                   "carimbar o CNPJ verificado no lugar do slug"],
    )
