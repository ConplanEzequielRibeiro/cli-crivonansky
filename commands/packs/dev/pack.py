"""Pack ``/dev``: tasks do runfile, git e scaffold de packs."""

from core.packs.args import Action, Option
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="dev",
    DESCRIPTION="Tasks do runfile, comandos git e scaffolds",
    SUBS={
        "run": SubCommand(
            "",
            "commands.packs.dev.handlers.run:run",
            "Executa tasks do runfile.py",
            default_action="run",
            actions=(
                Action(
                    "run",
                    "Executa uma task",
                    options=(
                        Option("task", default="default", metavar="nome"),
                        Option("watch", type="bool", help="Executa em modo watch"),
                    ),
                ),
                Action("list", "Lista as tasks registradas"),
                Action("init", "Cria um runfile.py de exemplo"),
            ),
        ),
        "git": SubCommand(
            "",
            "commands.packs.dev.handlers.git:run",
            "Executa um comando git (precisa começar com 'git')",
            options=(
                Option("root-dir", required=True, metavar="dir"),
                Option("command", required=True, metavar="cmd"),
            ),
        ),
        "plugin": SubCommand(
            "",
            "commands.packs.dev.handlers.plugin:run",
            "Gera o scaffold de um pack",
            options=(Option("name", required=True, metavar="nome"),),
        ),
    },
)
