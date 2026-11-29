"""Catálogo de comandos exposto pelo servidor MCP.

Lê os manifestos dos packs via ``core.packs.registry.discover()`` e devolve
metadados serializáveis (comando, subcomandos, ações, opções e intent). Nada de
handlers: o catálogo é barato e não importa PyYAML/sqlglot.
"""

from __future__ import annotations

from core.packs.args import usage_lines
from core.packs.manifest import PackManifest
from core.packs.registry import check_duplicates, discover

from .policy import classify, describe


def manifests(package: str = "commands.packs") -> list[tuple[str, PackManifest]]:
    """``(pasta, manifesto)`` de todos os packs registrados."""
    found = discover(package)
    check_duplicates(found)
    return found


def _options(options) -> list[dict]:
    return [
        {
            "name": f"--{option.name}",
            "key": option.key,
            "type": option.type,
            "required": option.required,
            "repeatable": option.repeatable,
            "choices": list(option.choices),
            "has_default": option.has_default,
            "default": option.default_value(),
            "help": option.help,
        }
        for option in options
    ]


def _supports(spec, option_name: str) -> bool:
    if any(option.name == option_name for option in spec.options):
        return True
    return any(
        option.name == option_name
        for action in spec.actions
        for option in action.options
    )


def _subcommand(pack: str, name: str, spec, config: dict | None) -> dict:
    base = classify(f"/{pack}", [name], config)
    return {
        "name": name,
        "description": spec.description,
        "usage": usage_lines(pack, name, spec),
        "intent": base.intent,
        "note": base.reason,
        "passthrough": spec.passthrough,
        "actions": [
            {
                "name": action.name,
                "description": action.description,
                "options": _options(action.options),
            }
            for action in spec.actions
        ],
        "options": _options(spec.options),
        "supports_yes": _supports(spec, "yes"),
        "supports_dry_run": _supports(spec, "dry-run"),
        "supports_no_clipboard": spec.passthrough
        or _supports(spec, "no-clipboard"),
    }


def commands(config: dict | None = None, package: str = "commands.packs") -> list[dict]:
    """Catálogo completo, em ordem estável de descoberta."""
    result: list[dict] = []
    for folder, manifest in manifests(package):
        label, note = describe(manifest.COMMAND, config)
        result.append(
            {
                "command": f"/{manifest.COMMAND}",
                "folder": folder,
                "description": manifest.DESCRIPTION,
                "intent": label,
                "note": note,
                "subcommands": [
                    _subcommand(manifest.COMMAND, name, spec, config)
                    for name, spec in manifest.SUBS.items()
                ],
            }
        )
    return result


def find(command: str, config: dict | None = None):
    """Manifesto do comando (com ou sem ``/``); ``None`` quando não existe."""
    key = str(command or "").strip().lstrip("/").lower()
    for _folder, manifest in manifests():
        if manifest.COMMAND.lower() == key:
            return manifest
    return None


def find_subcommand(manifest: PackManifest, name: str):
    return manifest.SUBS.get(str(name or "").strip().lower())


def supports(manifest: PackManifest, sub: str, option_name: str) -> bool:
    spec = find_subcommand(manifest, sub)
    return bool(spec and _supports(spec, option_name))


def is_passthrough(manifest: PackManifest, sub: str) -> bool:
    spec = find_subcommand(manifest, sub)
    return bool(spec and spec.passthrough)
