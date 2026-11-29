"""Handlers dos subcomandos comuns aos packs do harness.

Cada função é o alvo de um ``SubCommand``: recebe o ``PackCommand`` e ou os
``Args`` já validados pelo core, ou a ``argv`` crua (subcomando ``run``).
A implementação fica em ``harness_core.commands``; aqui só há adaptação.
"""

from __future__ import annotations


def _config(args) -> str | None:
    """``--config`` já vem como chave snake_case no Args."""
    return args.get("config")


# ---------------------------------------------------------------------------
# `run` (passthrough)
# ---------------------------------------------------------------------------
def run_task(pack, argv):
    from commands.complements.harness_core import commands
    from commands.complements.harness_core.args import extract_config, parse_run_args
    from core.packs.args import ArgError

    config_path, rest = extract_config(list(argv))
    try:
        task, params, flags = parse_run_args(rest)
    except ArgError as exc:
        print(f"[{pack.name}] {exc.message}")
        return False, exc.payload()
    if not task:
        print(f"[{pack.name}] informe a tarefa")
        return False, {"error": "tarefa ausente"}

    return commands.run_task(
        pack.manifest.NAME,
        config_path,
        task,
        params,
        yes=flags["yes"],
        dry_run=flags["dry_run"],
        no_clipboard=flags["no_clipboard"],
    )


# ---------------------------------------------------------------------------
# Subcomandos tipados
# ---------------------------------------------------------------------------
def exec_blocks(pack, args):
    from commands.complements.harness_core import commands

    return commands.exec_blocks(
        pack.manifest.NAME,
        _config(args),
        file=args.get("file"),
        stdin=args.get("stdin", False),
        yes=args.get("yes", False),
        dry_run=args.get("dry_run", False),
        no_clipboard=args.get("no_clipboard", False),
    )


def list_tasks(pack, args):
    from commands.complements.harness_core import commands

    return commands.list_tasks(pack.manifest.NAME, _config(args))


def list_runs(pack, args):
    from commands.complements.harness_core import commands

    return commands.list_runs(
        pack.manifest.NAME, _config(args), args.get("last", 10)
    )


def render_prompt(pack, args):
    from commands.complements.harness_core import commands

    return commands.render_prompt(
        pack.manifest.NAME,
        _config(args),
        no_clipboard=args.get("no_clipboard", False),
    )


def env_check(pack, args):
    from commands.complements.harness_core import commands

    return commands.env_check(pack.manifest.NAME, _config(args))
