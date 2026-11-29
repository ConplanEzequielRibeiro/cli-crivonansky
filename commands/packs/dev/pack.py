"""Pack ``/dev``: tasks do runfile, git e scaffold de packs."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="dev",
    DESCRIPTION="Tasks do runfile, comandos git e scaffolds",
    SUBS={
        "run": SubCommand(
            "<task> | watch <task> | list | init",
            "commands.packs.dev.handlers.run:run",
            "Executa tasks do runfile.py (gramática antiga do /run mantida)",
        ),
        "git": SubCommand(
            '--root-dir "<dir>" --command "<git ...>"',
            "commands.packs.dev.handlers.git:run",
            "Executa um comando git (precisa começar com 'git')",
        ),
        "plugin": SubCommand(
            "--name <nome>",
            "commands.packs.dev.handlers.plugin:run",
            "Gera o scaffold de um pack",
        ),
    },
)
