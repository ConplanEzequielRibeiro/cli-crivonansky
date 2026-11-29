"""Pack ``/desktop``: apps, tarefas e métricas (Windows)."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="desktop",
    DESCRIPTION="Apps, tarefas e métricas do desktop (Windows)",
    CONFIG_SECTION="desktop",
    PLATFORM="win32",
    SUBS={
        "apps": SubCommand(
            '--app <nome> [--desktop N] [--params "..."] | --workspace <nome>',
            "commands.packs.desktop.handlers.apps:run",
            "Inicia aplicativos e move para o Virtual Desktop",
        ),
        "task": SubCommand(
            "start|resume|report|list <codigo>",
            "commands.packs.desktop.handlers.task:run",
            "Controle de tarefas em uma nova janela",
        ),
        "metrics": SubCommand(
            "[--file <caminho>]",
            "commands.packs.desktop.handlers.metrics:run",
            "Relatório trimestral de métricas",
        ),
    },
)
