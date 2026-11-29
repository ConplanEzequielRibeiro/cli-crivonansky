"""Registro leve dos packs do harness.

Os manifestos vivem em ``commands/packs/<pack>/pack.py`` e são descobertos pelo
registry do core. Este módulo não importa handlers: só lê as constantes do
manifesto (``TASKS``, ``COMMAND``...) e delega o carregamento a ``LOAD_TASKS``.
"""

from __future__ import annotations

from typing import Iterable

from .pack_manifest import HarnessPackManifest

CORE = "core"
CORE_TASKS = ("env:check", "prompt")

_CACHE: dict[str, HarnessPackManifest] | None = None
_OWNER: dict[str, str] | None = None


def manifests() -> dict[str, HarnessPackManifest]:
    """Manifestos do harness por id de pack (``harness_exec``, ...)."""
    global _CACHE
    if _CACHE is None:
        from core.packs.registry import discover

        _CACHE = {
            folder: manifest
            for folder, manifest in discover()
            if isinstance(manifest, HarnessPackManifest)
        }
    return dict(_CACHE)


def build_owner(items: Iterable[tuple[str, Iterable[str]]]) -> dict[str, str]:
    """Constrói ``tarefa -> pack``; nome duplicado é erro fatal."""
    owner: dict[str, str] = {}
    for pack, tasks in items:
        for task in tasks:
            if task in owner:
                raise ValueError(
                    f"tarefa duplicada: {task} em {owner[task]} e {pack}"
                )
            owner[task] = pack
    return owner


def owner_map(refresh: bool = False) -> dict[str, str]:
    """Mapa completo ``tarefa -> pack`` (inclui as tarefas de core)."""
    global _OWNER
    if _OWNER is None or refresh:
        items = [(name, manifest.TASKS) for name, manifest in manifests().items()]
        items.append((CORE, CORE_TASKS))
        _OWNER = build_owner(items)
    return dict(_OWNER)


def owner_of(task: str) -> str | None:
    return owner_map().get(task)


def pack_tasks(pack: str) -> list[str]:
    if pack == CORE:
        return list(CORE_TASKS)
    return list(manifests()[pack].TASKS)


def pack_command(pack: str) -> str | None:
    if pack == CORE:
        return None
    return str(manifests()[pack].COMMAND)


def config_key(pack: str) -> str:
    """Chave curta em ``plugins.*`` (harness_exec -> exec)."""
    return pack[len("harness_"):] if pack.startswith("harness_") else pack


def is_enabled(config: dict, pack: str) -> bool:
    """Pack habilitado? ``plugins.<chave>.enabled`` (padrão: true)."""
    if pack in ("harness", CORE):
        return True
    node = (config.get("plugins") or {}).get(config_key(pack)) or {}
    return node.get("enabled", True) is not False


def load_tasks() -> None:
    """Carrega os handlers de todos os packs do harness (cada um é lazy)."""
    for manifest in manifests().values():
        loader = manifest.LOAD_TASKS
        if loader is not None:
            loader()
