"""Registro leve do pack de mapeamento (um único ``/harness``)."""

from __future__ import annotations

from typing import Iterable

from .pack_manifest import HarnessPackManifest

PACK = "harness"
CORE = "core"
CORE_TASKS = ("env:check", "prompt")

_CACHE: dict[str, HarnessPackManifest] | None = None
_OWNER: dict[str, str] | None = None


def manifests() -> dict[str, HarnessPackManifest]:
    """Manifestos do harness por id de pack (``harness``)."""
    global _CACHE
    if _CACHE is None:
        from core.packs.registry import discover

        _CACHE = {
            folder: manifest
            for folder, manifest in discover()
            if isinstance(manifest, HarnessPackManifest)
        }
    return dict(_CACHE)


def harness_manifest() -> HarnessPackManifest:
    return manifests()[PACK]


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
    """Mapa completo ``tarefa -> dono`` (inclui as tarefas de core)."""
    global _OWNER
    if _OWNER is None or refresh:
        items = [
            (PACK, harness_manifest().TASKS),
            (CORE, CORE_TASKS),
        ]
        _OWNER = build_owner(items)
    return dict(_OWNER)


def owner_of(task: str) -> str | None:
    return owner_map().get(task)


def pack_tasks(pack: str) -> list[str]:
    if pack == CORE:
        return list(CORE_TASKS)
    return list(harness_manifest().TASKS)


def pack_command(pack: str) -> str | None:
    """Comando que executa o dono (a família é toda ``/harness``)."""
    if pack == CORE:
        return None
    return PACK


def pack_label(pack: str) -> str:
    return pack if pack == CORE else PACK


def config_key(pack: str) -> str:
    return PACK


def is_enabled(config: dict | None, pack: str) -> bool:
    """Pack habilitado? (``plugins.harness.enabled``, padrão ``true``)."""
    config = config or {}
    plugins = config.get("plugins") or {}
    node = plugins.get(PACK) or {}
    return node.get("enabled", True) is not False


def allows(pack: str | None, owner: str | None) -> bool:
    """O comando ``pack`` pode executar uma tarefa do dono ``owner``?"""
    return not owner or owner == CORE or not pack or owner == pack or pack == PACK


def load_tasks() -> None:
    """Carrega os handlers de todas as tarefas (um loader, lazy)."""
    loader = harness_manifest().LOAD_TASKS
    if loader is not None:
        loader()


__all__ = [
    "CORE",
    "CORE_TASKS",
    "PACK",
    "allows",
    "build_owner",
    "config_key",
    "harness_manifest",
    "is_enabled",
    "load_tasks",
    "manifests",
    "owner_map",
    "owner_of",
    "pack_command",
    "pack_label",
    "pack_tasks",
]
