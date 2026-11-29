"""Descoberta dos packs em ``commands/packs/<nome>/pack.py``."""

from __future__ import annotations

import importlib
import importlib.util
import os

from core.packs.dispatch import PackCommand
from core.packs.manifest import PackManifest


def package_root(package: str = "commands.packs") -> str | None:
    """Diretório da package dos packs (``None`` quando ela não existe)."""
    try:
        spec = importlib.util.find_spec(package)
    except ModuleNotFoundError:
        return None
    if spec is None or not spec.submodule_search_locations:
        return None
    return list(spec.submodule_search_locations)[0]


def discover(package: str = "commands.packs") -> list[tuple[str, PackManifest]]:
    """Lista ``(pasta, manifesto)`` dos packs encontrados, em ordem estável."""
    root = package_root(package)
    if root is None:
        return []

    found: list[tuple[str, PackManifest]] = []
    for folder in sorted(os.listdir(root)):
        pack_file = os.path.join(root, folder, "pack.py")
        if not os.path.isfile(pack_file):
            continue
        module = importlib.import_module(f"{package}.{folder}.pack")
        manifest = getattr(module, "PACK", None)
        if not isinstance(manifest, PackManifest):
            raise ValueError(
                f"{package}.{folder}.pack deve expor um PackManifest em PACK"
            )
        found.append((folder, manifest))
    return found


def check_duplicates(found: list[tuple[str, PackManifest]]) -> None:
    """Falha se dois packs registrarem o mesmo comando."""
    seen: dict[str, str] = {}
    for folder, manifest in found:
        name = manifest.COMMAND
        if name in seen:
            raise ValueError(
                f"comando duplicado: /{name} ({seen[name]} e {folder})"
            )
        seen[name] = folder


def load_packs(registry, context=None, package: str = "commands.packs") -> list[str]:
    """Registra um ``Command`` por pack. Devolve os nomes registrados."""
    found = discover(package)
    check_duplicates(found)

    registered: list[str] = []
    for _folder, manifest in found:
        command = PackCommand(manifest)
        command.context = context
        registry.register(f"/{manifest.COMMAND}", command)
        registered.append(manifest.COMMAND)
    return registered
