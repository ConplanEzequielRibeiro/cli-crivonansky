"""Pack ``/watcher``: observadores de clipboard e pasta."""

from core.packs.args import Option
from core.packs.manifest import PackManifest, SubCommand

_HANDLERS = "commands.packs.watcher.handlers"

PACK = PackManifest(
    COMMAND="watcher",
    DESCRIPTION="Observadores de clipboard e pasta que executam comandos",
    CONFIG_SECTION="watcher",
    SUBS={
        "run": SubCommand(
            "",
            f"{_HANDLERS}.run:run",
            "Executa os blocos de um texto, arquivo ou do clipboard, uma vez",
            options=(
                Option("text", metavar="texto", help="Texto com blocos crivonansky"),
                Option("file", type="path", metavar="caminho"),
                Option(
                    "clipboard",
                    type="bool",
                    help="Lê o clipboard uma vez",
                ),
                Option(
                    "dry-run",
                    type="bool",
                    help="Mostra a classificação sem executar",
                ),
                Option(
                    "max-commands",
                    type="int",
                    metavar="n",
                    help="Limite de comandos por execução (0 = sem limite)",
                ),
            ),
        ),
    },
)
