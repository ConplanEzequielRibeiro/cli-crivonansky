"""Atalhos dos packs do harness (``state list``, ``clean runs``...).

São subcomandos reais com tarefa fixa e ``passthrough``: a ``argv`` restante é
entregue ao mesmo parser do ``run`` (``--chave valor``, ``--yes``, ``--dry-run``).
"""

from __future__ import annotations

from .common import run_task


def state_save(pack, argv):
    return run_task(pack, ["state:save", *argv])


def state_load(pack, argv):
    args = list(argv)
    if args and not args[0].startswith("--"):
        args = ["--name", *args]
    return run_task(pack, ["state:load", *args])


def state_list(pack, argv):
    return run_task(pack, ["state:list", *argv])


def clean_artifacts(pack, argv):
    return run_task(pack, ["clean:artifacts", *argv])


def clean_runs(pack, argv):
    return run_task(pack, ["clean:runs", *argv])


def patch_apply(pack, argv):
    return run_task(pack, ["patch:apply", *argv])


def cli_list(pack, argv):
    return run_task(pack, ["cli:list", *argv])


def watch_clip(pack, argv):
    return run_task(pack, ["watch:clip", *argv])


def watch_downloads(pack, argv):
    return run_task(pack, ["watch:downloads", *argv])
