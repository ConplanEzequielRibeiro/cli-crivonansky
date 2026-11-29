"""Parsing comum dos comandos do harness.

Um único lugar para ``--config``, ``--yes``/``--dry-run``/``--no-clipboard`` e
parâmetros de tarefa. O formato é o mesmo dos packs: ``--chave valor`` ou
``--chave=valor``, kebab-case na CLI e snake_case no dict.
"""

from __future__ import annotations

from core.packs.args import ArgError, normalize

GLOBAL_FLAGS = ("yes", "dry_run", "no_clipboard")


def extract_config(argv: list[str]) -> tuple[str | None, list[str]]:
    """Remove e devolve ``--config CAMINHO`` de ``argv``."""
    args = list(argv)
    path = None
    index = 0

    while index < len(args):
        item = args[index]
        if item == "--config":
            if index + 1 < len(args):
                path = args[index + 1]
                del args[index : index + 2]
                continue
        elif item.startswith("--config="):
            path = item.split("=", 1)[1]
            del args[index]
            continue
        index += 1

    return path, args


def parse_run_args(argv: list[str]) -> tuple[str | None, dict, dict]:
    """Divide ``argv`` em ``(task, params, flags)``.

    A tarefa é o primeiro token posicional (seletor de ação); todo o resto é
    opção nomeada. ``--param`` foi removido: use ``--chave valor``.
    """
    task = None
    params: dict = {}
    flags = {"yes": False, "dry_run": False, "no_clipboard": False}

    index = 0
    while index < len(argv):
        item = argv[index]

        if item == "--yes":
            flags["yes"] = True
        elif item == "--dry-run":
            flags["dry_run"] = True
        elif item == "--no-clipboard":
            flags["no_clipboard"] = True
        elif item.startswith("--"):
            body = item[2:]
            key, equals, inline = body.partition("=")
            if not key:
                raise ArgError(
                    "unknown_option",
                    f"opção desconhecida: {item}",
                    option=item,
                )
            if key == "param":
                raise ArgError(
                    "unknown_option",
                    "--param foi removido; use --<chave> <valor> "
                    "(ex.: --split-map=true)",
                    option="--param",
                )
            key = normalize(key)
            if equals:
                params[key] = inline
            elif index + 1 < len(argv) and not argv[index + 1].startswith("--"):
                index += 1
                params[key] = argv[index]
            else:
                params[key] = True
        elif task is None:
            task = item
        else:
            raise ArgError(
                "unexpected_argument",
                f"argumento inesperado: {item}",
                argument=item,
            )

        index += 1

    return task, params, flags
