"""Despacho de ``/<pack> <sub> ...``."""

from __future__ import annotations

import sys

from rich.markup import escape

from core.command import Command
from core.packs.manifest import PackManifest, SubCommand

_HELP_TOKENS = ("--help", "-h", "help")


class PackCommand(Command):
    """Um ``Command`` por pack: roteia o subcomando para o handler lazy."""

    owns_help = True

    def __init__(self, manifest: PackManifest):
        super().__init__()
        self.manifest = manifest
        self.name = manifest.COMMAND
        self.description = manifest.DESCRIPTION

    # ------------------------------------------------------------------ help
    def _sub_usage(self, sub: str, spec: SubCommand) -> str:
        line = f"/{self.name} {sub} {spec.usage}".rstrip()
        if spec.description:
            line = f"{line}\n  {spec.description}"
        return line

    def get_usage(self) -> str:
        lines = [f"/{self.name} - {self.description}", "", "Uso:"]
        for sub, spec in self.manifest.SUBS.items():
            lines.append(f"  /{self.name} {sub} {spec.usage}".rstrip())
        return "\n".join(lines)

    # ------------------------------------------------------------------ exec
    def platform_error(self) -> str | None:
        platform = self.manifest.PLATFORM
        if platform and sys.platform != platform:
            return (
                f"o pack /{self.name} exige a plataforma '{platform}' "
                f"(atual: '{sys.platform}')"
            )
        return None

    def execute(self, args):
        error = self.platform_error()
        if error:
            print(f"[red]{error}[/red]")
            return False, {"error": error, "platform": self.manifest.PLATFORM}

        if not args:
            print(self.get_usage())
            return False, {
                "error": "informe um subcomando",
                "subcommands": sorted(self.manifest.SUBS),
            }

        sub, rest = args[0], args[1:]

        if sub in _HELP_TOKENS:
            print(self.get_usage())
            return True, {"help": True}

        spec = self.manifest.SUBS.get(sub)
        if spec is None:
            print(f"[red]subcomando desconhecido: {escape(sub)}[/red]")
            print(self.get_usage())
            return False, {
                "error": f"subcomando desconhecido: {sub}",
                "subcommands": sorted(self.manifest.SUBS),
            }

        if any(token in _HELP_TOKENS for token in rest):
            print(self._sub_usage(sub, spec))
            return True, {"help": True}

        result = spec.load()(self, list(rest))
        if result is None:  # contrato defensivo do executor
            return True, None
        return result
