"""Registro de fatores de risco: vocabulario controlado, nao prosa.

Motivacao, de uma medicao real. Rodamos o agente de credito em ISA, TAESA e
CSN e cruzamos os `Trigger` que os tres emitiram:

    external_ref compartilhado entre emissores: nenhum
    search_term  compartilhado entre emissores: nenhum

ISA e TAESA sao transmissoras expostas ao MESMO processo do TCU sobre a RBSE,
e so a ISA nomeou `TC 012.715/2017-4`. Pior: cada agente prefixou os proprios
termos de busca com o nome do emissor ("TAESA covenant divida liquida EBITDA",
"CSN rating Fitch"), o que torna a intersecao vazia por construcao.

A licao: um agente que analisa um emissor sozinho nao tem como escolher, por
conta propria, um identificador que coincida com o que outro agente escolheu.
Detectar fator comum por intersecao de texto livre nunca vai funcionar.

Entao o fator vira enum. O modelo PROPOE a que fatores um credito esta exposto,
escolhendo de uma lista fechada; o Python CONFERE a intersecao e soma a
exposicao. Mesmo principio do resto do pipeline, um nivel acima.

Um fator ausente do registro nao pode ser inventado no JSON: `resolve()` recusa.
Fatores se acrescentam AQUI, com revisao, e nao no meio de uma analise.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FactorKind(str, Enum):
    REGULATORY = "regulatorio"      # uma decisao de orgao publico move varios nomes
    MACRO = "macro"                 # indexador, juros, cambio
    COMMODITY = "commodity"
    SECTOR = "setorial"
    STRUCTURAL = "estrutural"       # subordinacao, garantia, governanca
    COUNTERPARTY = "contraparte"


@dataclass(frozen=True)
class Factor:
    id: str
    label: str
    kind: FactorKind
    note: str = ""


# O registro. Cresce com revisao humana, nunca no meio de uma analise.
_REGISTRY: tuple[Factor, ...] = (
    # --- regulatorios: o caso que motivou tudo isto ---
    Factor("TCU_RBSE", "TCU — componente financeiro da RBSE (TC 012.715/2017-4)",
           FactorKind.REGULATORY,
           "Atinge TODA transmissora com ativos pre-2000 indenizados. Uma decisao, "
           "varios emissores. Tres nomes AAA aqui nao sao tres posicoes."),
    Factor("ANEEL_REVISAO_TARIFARIA", "ANEEL — revisao periodica da RAP",
           FactorKind.REGULATORY),
    Factor("ANEEL_ATRASO_OBRA", "ANEEL — atraso de energizacao / multa",
           FactorKind.REGULATORY),
    Factor("ANTIDUMPING_ACO", "Antidumping / tarifas sobre aco",
           FactorKind.REGULATORY),

    # --- macro: NIVEL DE INSTRUMENTO, derivados de Position.index ---
    # Nao se etiqueta indexador no emissor. A ISA tem uma debenture em IPCA e
    # outra em CDI: marcar o EMISSOR como 'IPCA' contaria as duas na exposicao
    # a juros reais e inflaria o fator (67% em vez de 57%, na primeira medicao).
    Factor("CDI", "Exposicao a CDI (juros nominais)", FactorKind.MACRO),
    Factor("IPCA", "Exposicao a IPCA (juros reais)", FactorKind.MACRO),
    Factor("SELIC", "Exposicao a Selic", FactorKind.MACRO),
    Factor("PRE", "Prefixado", FactorKind.MACRO),
    # FX e do emissor, nao do papel: uma debenture em BRL de uma exportadora
    # carrega risco cambial pelo balanco do devedor.
    Factor("FX_USD", "Cambio USD/BRL no balanco do emissor", FactorKind.STRUCTURAL),

    # --- commodity ---
    Factor("MINERIO_FERRO", "Preco do minerio de ferro", FactorKind.COMMODITY),
    Factor("ACO_SPREAD", "Metal spread (preco do aco - custo de insumo)",
           FactorKind.COMMODITY),
    Factor("CIMENTO", "Preco do cimento", FactorKind.COMMODITY),

    # --- setoriais ---
    Factor("TRANSMISSAO_RAP", "Receita de transmissao contratada (RAP)",
           FactorKind.SECTOR,
           "Risco de demanda quase nulo. E o que justifica tolerar 3,5-4,0x."),
    Factor("SIDERURGIA_CICLO", "Ciclo siderurgico", FactorKind.SECTOR),
    Factor("CONSTRUCAO_CIVIL", "Ciclo de construcao civil", FactorKind.SECTOR),

    # --- estruturais ---
    Factor("HOLDCO_SUBORDINACAO", "Subordinacao estrutural do holding",
           FactorKind.STRUCTURAL,
           "EBITDA numa controlada listada; minoritarios, covenants e politica de "
           "dividendos da controlada ficam entre o credor do holding e o caixa."),
    Factor("DIVIDA_FORA_DO_INDICADOR", "Divida em substancia fora do indicador manchete",
           FactorKind.STRUCTURAL,
           "Risco sacado, pre-pagamento de commodity, arrendamentos. Nao aparece na "
           "alavancagem reportada e aparece na recuperacao."),
    Factor("COVENANT_NAO_DIVULGADO", "Covenant reconhecido sem limiar publicado",
           FactorKind.STRUCTURAL,
           "A distancia ate a parede e desconhecida, nao infinita."),
    Factor("PAYOUT_INTEGRAL", "Politica de distribuicao integral do lucro",
           FactorKind.STRUCTURAL),
    Factor("REFINANCIAMENTO", "Dependencia de refinanciamento / muro de vencimentos",
           FactorKind.STRUCTURAL),

    # --- contraparte ---
    Factor("PPA_CONTRAPARTE", "Contraparte de PPA", FactorKind.COUNTERPARTY),
)

FACTORS: dict[str, Factor] = {f.id: f for f in _REGISTRY}


class UnknownFactor(ValueError):
    """Id fora do registro. Nao se inventa fator no meio de uma analise."""


def resolve(factor_id: str) -> Factor:
    try:
        return FACTORS[factor_id]
    except KeyError:
        raise UnknownFactor(
            f"fator {factor_id!r} nao existe. Escolha um de: "
            f"{', '.join(sorted(FACTORS))}. Para criar um novo, edite "
            f"portfolio/factors.py -- e um ato de curadoria, com revisao."
        ) from None


def by_kind(kind: FactorKind) -> list[Factor]:
    return [f for f in _REGISTRY if f.kind is kind]


def is_instrument_level(factor_id: str) -> bool:
    """Fatores MACRO vem de `Position.index`, nunca de uma etiqueta no emissor."""
    return resolve(factor_id).kind is FactorKind.MACRO


# Ligacao indexador -> fator. Unica fonte de verdade dessa correspondencia.
INDEX_TO_FACTOR: dict[str, str] = {"CDI": "CDI", "IPCA": "IPCA",
                                   "SELIC": "SELIC", "PRE": "PRE"}


def catalog() -> str:
    """Impresso para o agente colar no contexto antes de etiquetar."""
    out = []
    for kind in FactorKind:
        fs = by_kind(kind)
        if not fs:
            continue
        out.append(f"\n{kind.value.upper()}")
        for f in fs:
            out.append(f"  {f.id:<28}{f.label}")
            if f.note:
                out.append(f"  {'':<28}  ({f.note})")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{len(FACTORS)} fatores registrados")
    print(catalog())
