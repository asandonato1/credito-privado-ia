"""Ler e escrever o `Mandate` como JSON — para que o mandato seja um dado
editavel, nao codigo.

Por que existe: ate aqui o mandato era um literal Python (`mandato.py`). Isso
acopla "mudar uma regra do fundo" a "editar codigo e reimportar". O objetivo
deste modulo e cortar esse acoplamento: o mandato passa a viver num arquivo de
dados que voce edita e revalida, e a validacao — que e a parte interessante —
continua sendo a mesma do esquema pydantic (`mandate.py`), nem uma linha a mais.

Duas decisoes de projeto:

1. **JSON com comentarios (JSONC).** JSON puro nao aceita comentario, e um
   mandato sem explicacao de campo e um convite a editar o numero errado. O
   carregador remove `// ...` e `/* ... */` ANTES de entregar ao `json`, sem se
   deixar enganar por `//` dentro de string. O arquivo continua sendo JSON
   valido depois de tirados os comentarios — nao inventamos JSON5 (nada de
   virgula sobrando, chave sem aspas): o que se ganha em conveniencia ali se
   perde em previsibilidade do erro.

2. **A validacao e a do esquema, e o erro e legivel.** `load_mandate` nao
   afrouxa nada: os mesmos `model_validator` que recusam `max_per_factor <
   max_per_issuer` ou `long_vol_delta_hedged` sem `net_delta_band` disparam
   aqui. A CLI traduz o `ValidationError` do pydantic para "campo: motivo", que
   e o que se quer ao TESTAR o mandato editando o JSON de proposito.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .mandate import Mandate


# --------------------------------------------------------------------------
# JSONC: comentarios fora, respeitando strings
# --------------------------------------------------------------------------

def strip_jsonc(text: str) -> str:
    """Remove `//` de linha e `/* */` de bloco. Um `//` DENTRO de string
    (ex.: uma URL num campo de texto) e preservado — por isso o scanner
    rastreia se esta dentro de aspas, e nao um regex ingenuo."""
    out: list[str] = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:      # escape: copia o proximo verbatim
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


# --------------------------------------------------------------------------
# Carregar / gravar
# --------------------------------------------------------------------------

def load_mandate(path: str | Path) -> Mandate:
    """Le um `.json` ou `.jsonc` e devolve um `Mandate` validado.

    Propaga `json.JSONDecodeError` (sintaxe) e `pydantic.ValidationError`
    (regra do mandato) sem mascarar: a CLI e quem formata."""
    raw = Path(path).read_text(encoding="utf-8")
    data = json.loads(strip_jsonc(raw))
    return Mandate.model_validate(data)


def dump_mandate(mandate: Mandate, path: str | Path) -> None:
    """Grava o mandato como JSON puro (sem comentarios), UTF-8. Serve para
    regenerar um arquivo canonico a partir do objeto e conferir fidelidade."""
    text = json.dumps(mandate.model_dump(mode="json"), ensure_ascii=False, indent=2)
    Path(path).write_text(text + "\n", encoding="utf-8")


def mandate_schema() -> dict:
    """JSON Schema do mandato: enumera os vocabularios fechados (estrategias,
    tipos de ativo) e os tipos de cada campo. E o dicionario de dados
    autoritativo, sempre em sincronia com o esquema."""
    return Mandate.model_json_schema()


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _format_validation_error(exc: ValidationError) -> str:
    linhas = [f"MANDATO INVALIDO — {len(exc.errors())} problema(s):"]
    for e in exc.errors():
        loc = ".".join(str(p) for p in e["loc"]) or "(raiz)"
        msg = e["msg"]
        # pydantic prefixa ValueError de model_validator com "Value error, "
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        linhas.append(f"  {loc}: {msg}")
    return "\n".join(linhas)


def _summary(m: Mandate) -> str:
    u, c, r = m.universe, m.concentration, m.risk
    linhas = [
        f"MANDATO OK — {m.name}",
        f"  estrategia         {m.strategy.value}",
        f"  indexadores        {', '.join(u.indices) or '(sem restricao)'}",
        f"  rating minimo      {u.min_rating}",
        f"  hedge obrigatorio  {', '.join(u.require_hedge_for_indices) or '(nenhum)'}",
        f"  teto por emissor   {c.max_per_issuer:.0%}",
        f"  teto por fator     {c.max_per_factor:.0%}",
        f"  duration de taxa   {r.duration_band}",
        f"  spread duration    max {r.max_spread_duration}",
    ]
    if m.benchmark:
        b = m.benchmark
        linhas.append(f"  benchmark          {b.id} + {b.excess_return_target_bps} bps")
    return "\n".join(linhas)


def _main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print("uso:\n"
              "  python -m portfolio.mandate_io validate <mandato.jsonc>\n"
              "  python -m portfolio.mandate_io schema [saida.json]")
        return 0

    cmd = argv[0]

    if cmd == "validate":
        if len(argv) < 2:
            print("validate exige o caminho do mandato", file=sys.stderr)
            return 2
        path = argv[1]
        try:
            m = load_mandate(path)
        except FileNotFoundError:
            print(f"arquivo nao encontrado: {path}", file=sys.stderr)
            return 2
        except json.JSONDecodeError as e:
            print(f"JSON MAL FORMADO em {path}\n  linha {e.lineno}, coluna "
                  f"{e.colno}: {e.msg}", file=sys.stderr)
            return 1
        except ValidationError as e:
            print(_format_validation_error(e), file=sys.stderr)
            return 1
        print(_summary(m))
        return 0

    if cmd == "schema":
        text = json.dumps(mandate_schema(), ensure_ascii=False, indent=2)
        if len(argv) >= 2:
            Path(argv[1]).write_text(text + "\n", encoding="utf-8")
            print(f"schema gravado em {argv[1]}")
        else:
            print(text)
        return 0

    print(f"comando desconhecido: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
