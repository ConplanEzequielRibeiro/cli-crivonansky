"""Pack ``/desktop``: apps, tarefas e métricas (Windows)."""

from core.packs.args import Action, Option
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="desktop",
    DESCRIPTION="Apps, tarefas e métricas do desktop (Windows)",
    CONFIG_SECTION="desktop",
    PLATFORM="win32",
    SUBS={
        "apps": SubCommand(
            "",
            "commands.packs.desktop.handlers.apps:run",
            "Inicia aplicativos e move para o Virtual Desktop",
            options=(
                Option("app", metavar="nome"),
                Option("desktop", type="int", metavar="N"),
                Option("params", metavar="texto"),
                Option("workspace", metavar="nome"),
            ),
        ),
        "task": SubCommand(
            "",
            "commands.packs.desktop.handlers.task:run",
            "Controle de tarefas em uma nova janela",
            actions=(
                Action(
                    "start",
                    "Inicia a contagem",
                    options=(Option("code", required=True, metavar="codigo"),),
                ),
                Action(
                    "resume",
                    "Retoma a contagem",
                    options=(Option("code", required=True, metavar="codigo"),),
                ),
                Action(
                    "report",
                    "Mostra o relatório da task",
                    options=(Option("code", required=True, metavar="codigo"),),
                ),
                Action("list", "Lista as tasks cadastradas"),
            ),
        ),
        "metrics": SubCommand(
            "",
            "commands.packs.desktop.handlers.metrics:run",
            "Relatório trimestral de métricas",
            options=(Option("file", type="path", metavar="caminho"),),
        ),
    },
)
