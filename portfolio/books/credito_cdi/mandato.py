"""Mandato do fundo de credito privado indexado ao CDI.

O que o mandato diz, em portugues, e como cada frase vira uma conta:

    "indexado ao CDI, duration praticamente zero"
        -> risk.duration_band = (0,0 ; 0,25) sobre a duration de TAXA POS-HEDGE.
           Nao sobre a contratual: uma IPCA+ integralmente hedgeada em DAP tem
           duration de taxa ~0 mesmo tendo 7 anos de prazo.

    "admite debentures CDI(+) e IPCA(+) com hedge, apenas"
        -> universe.indices = ["CDI", "IPCA"]
        -> universe.require_hedge_for_indices = ["IPCA"]
           Sem a segunda linha, "com hedge" e uma frase que ninguem confere, e
           uma IPCA+ nua entra no book passando por todos os demais limites.

    "o hedge deve ser feito com DAP"
        -> universe.sec_types inclui FUT; o hedge e uma `Position` com
           `hedge_of` apontando o papel coberto e `dv01` medindo a cobertura.
           `hedge_of` sem `dv01` e recusado pelo esquema: um hedge sem
           sensibilidade e uma alegacao.

O limite que NAO estava no seu enunciado, e que decide o fundo:

    risk.max_spread_duration = 3,0 anos

O DAP zera a duration de taxa e nao encosta na duration de SPREAD DE CREDITO.
Um fundo "duration zero" com 3 anos de spread duration perde ~3% se o spread da
classe abrir 100 bps. Esse e o unico risco de mercado que sobra, e e o risco que
o gestor de credito de fato corre. Deixa-lo sem limite nao o elimina: torna-o
invisivel.
"""

from __future__ import annotations

from pathlib import Path

from ...mandate import Mandate
from ...mandate_io import load_mandate

# A fonte da verdade e o JSON ao lado, nao este arquivo. `build()` apenas o le e
# valida. Editar o mandato = editar `mandato.jsonc`; revalidar = `python -m
# portfolio.mandate_io validate <caminho>`.
MANDATO_JSONC = Path(__file__).with_name("mandato.jsonc")


def build() -> Mandate:
    return load_mandate(MANDATO_JSONC)
