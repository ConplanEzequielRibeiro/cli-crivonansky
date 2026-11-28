"""Comando /harness-cli — comandos da CLI sob a política do harness."""

from core.command import Command

from .complements.harness_core import cli


class HarnessCliCommand(Command):
    name = "harness-cli"
    description = "Harness · CLI (executa comandos do Crivonansky com política e redact)"
    pack = "harness_cli"
    help_text = """Uso:
  /harness-cli run cli:run --command "/comando args" [--timeout S] [--allow_destructive true] [--yes]
  /harness-cli list [--filter TEXTO]
  /harness-cli exec --clip | --file F | --stdin [--yes] [--dry-run] [--no-clipboard]
  /harness-cli tasks | runs [--last N] | prompt | env:check
  (opção global: --config CAMINHO)"""

    def execute(self, args):
        return cli.execute(self.pack, list(args))
