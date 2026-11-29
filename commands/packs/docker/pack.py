"""Pack ``/docker``: ambientes, contêineres e execução em Docker."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="docker",
    DESCRIPTION="Ambientes e contêineres Docker",
    CONFIG_SECTION="docker",
    SUBS={
        "env": SubCommand(
            "list [--running] | start <env...> | stop <env...> | init [--force]",
            "commands.packs.docker.handlers.env:run",
            "Gerencia ambientes docker compose (crivonansky.json)",
        ),
        "exec": SubCommand(
            '--container <nome> --command "<cmd>"',
            "commands.packs.docker.handlers.exec:run",
            "Executa um comando dentro de um container Linux",
        ),
        "shell": SubCommand(
            "<container>",
            "commands.packs.docker.handlers.shell:run",
            "Abre um terminal PowerShell conectado ao container",
        ),
        "logs": SubCommand(
            "<container> [--lines N]",
            "commands.packs.docker.handlers.logs:run",
            "Mostra as últimas linhas de log do container",
        ),
    },
)
