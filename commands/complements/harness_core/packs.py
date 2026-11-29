"""Registro leve dos packs e capacidades do harness.

Depois do F4 existe **um** pack registrado (``/harness``). As sete capacidades
(``harness_exec``, ``harness_patch``...) são metadados em
:mod:`commands.complements.harness_core.capabilities` e escopam ownership,
política e prompt sem virarem comandos.
"""

from __future__ import annotations

from typing import Iterable

from .capabilities import BY_KEY, BY_NAME, CAPABILITIES, NAMES
from .pack_manifest import HarnessPackManifest

CORE = "core"
CORE_TASKS = ("env:check", "prompt")

_CACHE: dict[str, HarnessPackManifest] | None = None
_OWNER: dict[str, str] | None = None


def capabilities():
    """Capacidades do harness (dados puros)."""
    return CAPABILITIES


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
    return manifests()["harness"]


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
            (capability.NAME, capability.TASKS) for capability in CAPABILITIES
        ]
        items.append(("harness", harness_manifest().TASKS))
        items.append((CORE, CORE_TASKS))
        _OWNER = build_owner(items)
    return dict(_OWNER)


def owner_of(task: str) -> str | None:
    return owner_map().get(task)


def pack_tasks(pack: str) -> list[str]:
    if pack == CORE:
        return list(CORE_TASKS)
    if pack in BY_NAME:
        return list(BY_NAME[pack].TASKS)
    return list(harness_manifest().TASKS)


def pack_command(pack: str) -> str | None:
    """Comando que executa o dono. Depois do F4, a família é toda ``/harness``."""
    if pack == CORE:
        return None
    return "harness"


def pack_label(pack: str) -> str:
    """Rótulo legado do dono (``harness-exec``), útil em mensagens."""
    if pack in BY_NAME:
        return BY_NAME[pack].COMMAND
    return "harness"


def config_key(pack: str) -> str:
    """Chave curta em ``plugins.*`` (harness_exec -> exec)."""
    if pack in BY_NAME:
        return BY_NAME[pack].KEY
    return "harness"


def is_enabled(config: dict | None, pack: str) -> bool:
    """Pack/capacidade habilitado?

    Aceita o formato legado ``plugins.<chave>.enabled`` e o novo
    ``plugins.harness.capabilities.<chave>.enabled``.
    """
    config = config or {}
    plugins = config.get("plugins") or {}

    if pack in ("harness", CORE):
        node = plugins.get("harness") or {}
        return node.get("enabled", True) is not False

    key = config_key(pack)
    legacy = plugins.get(key) or {}
    if "enabled" in legacy:
        return legacy["enabled"] is not False

    harness = plugins.get("harness") or {}
    caps = harness.get("capabilities") or {}
    node = caps.get(key) or {}
    return node.get("enabled", True) is not False


def allows(pack: str | None, owner: str | None) -> bool:
    """O comando ``pack`` pode executar uma tarefa do dono ``owner``?"""
    if not owner or owner == CORE:
        return True
    if not pack:
        return True
    if pack == "harness":
        return owner == "harness" or owner in BY_NAME
    return owner == pack


def policy_target(owner: str | None):
    """Objeto com ``DEFAULT_LLM_DENIED``/``TASKS`` para a política do dono."""
    if owner in BY_NAME:
        return BY_NAME[owner]
    return harness_manifest()


def policy_targets() -> list[tuple[str, object]]:
    """``(nome, alvo)`` para o diagnóstico de política (harness + capacidades)."""
    targets: list[tuple[str, object]] = [("harness", harness_manifest())]
    targets.extend((capability.NAME, capability) for capability in CAPABILITIES)
    return targets


def load_tasks() -> None:
    """Carrega os handlers de todas as tarefas (um loader, lazy)."""
    loader = harness_manifest().LOAD_TASKS
    if loader is not None:
        loader()


__all__ = [
    "CORE",
    "CORE_TASKS",
    "BY_KEY",
    "BY_NAME",
    "CAPABILITIES",
    "NAMES",
    "allows",
    "build_owner",
    "capabilities",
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
    "policy_target",
    "policy_targets",
]
