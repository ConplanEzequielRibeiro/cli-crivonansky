"""Pack ``/docker``: ambientes, contêineres e execução em Docker."""

from core.packs.args import Action, Option
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="docker",
    DESCRIPTION="Ambientes e contêineres Docker",
    CONFIG_SECTION="docker",
    SUBS={
        "env": SubCommand(
            "",
            "commands.packs.docker.handlers.env:run",
            "Gerencia ambientes docker compose (crivonansky.json)",
            actions=(
                Action(
                    "list",
                    "Lista ambientes e containers",
                    options=(Option("running", type="bool", help="Só ambientes ativos"),),
                ),
                Action(
                    "start",
                    "Sobe um ambiente",
                    options=(
                        Option(
                            "env",
                            type="list",
                            required=True,
                            metavar="nome",
                            help="Nome do ambiente (repetível ou separado por vírgula)",
                        ),
                    ),
                ),
                Action(
                    "stop",
                    "Derruba um ambiente",
                    options=(
                        Option(
                            "env",
                            type="list",
                            required=True,
                            metavar="nome",
                            help="Nome do ambiente (repetível ou separado por vírgula)",
                        ),
                    ),
                ),
                Action(
                    "init",
                    "Cria docker.environments no crivonansky.local.json",
                    options=(Option("force", type="bool", help="Sobrescreve a seção"),),
                ),
            ),
        ),
        "exec": SubCommand(
            "",
            "commands.packs.docker.handlers.exec:run",
            "Executa um comando dentro de um container Linux",
            options=(
                Option("container", required=True, metavar="nome"),
                Option("command", required=True, metavar="cmd"),
            ),
        ),
        "shell": SubCommand(
            "",
            "commands.packs.docker.handlers.shell:run",
            "Abre um terminal PowerShell conectado ao container",
            options=(Option("container", required=True, metavar="nome"),),
        ),
        "logs": SubCommand(
            "",
            "commands.packs.docker.handlers.logs:run",
            "Mostra as últimas linhas de log do container",
            options=(
                Option("container", required=True, metavar="nome"),
                Option("lines", type="int", default=100, metavar="N"),
            ),
        ),
    },
)
