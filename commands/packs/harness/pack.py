"""Pack ``/harness``: mapeamento de código-fonte e banco de dados."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    CONFIG_OPTION,
    NO_CLIPBOARD_OPTION,
    HarnessPackManifest,
)
from core.packs.args import Action, Option
from core.packs.manifest import SubCommand

_HANDLERS = "commands.packs.harness.handlers"

TASKS = (
    "code:skeleton",
    "code:search",
    "code:read",
    "code:outline",
    "code:symbol",
    "code:brief",
    "db:snapshot",
    "db:schema",
    "db:query",
    "db:links",
    "context:pack",
    "knowledge:verify",
    "audit:removal",
    "audit:verify",
    "graph:stats",
)


def _load_tasks() -> None:
    from commands.complements.harness.tasks import (  # noqa: F401
        audit,
        brief,
        db,
        env,
        file,
        graph,
        jit,
        knowledge,
        links,
        prompt,
        skeleton,
    )


PACK = HarnessPackManifest(
    COMMAND="harness",
    DESCRIPTION="Mapeamento: código-fonte, banco de dados e contexto",
    NAME="harness",
    TASKS=TASKS,
    LOAD_TASKS=_load_tasks,
    EXTRAS=("pyyaml", "sqlglot", "ast-grep-py"),
    SUBS={
        "install": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:install",
            "Instala o plugin (venv, dependências e config)",
            options=(
                Option("force", type="bool", help="Regenera a configuração"),
                Option("skip-docker", type="bool", help="Instala sem Docker"),
                Option("check-only", type="bool", help="Só valida pré-requisitos"),
                Option("python", metavar="caminho", help="Interpretador do venv"),
                CONFIG_OPTION,
            ),
        ),
        "start": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:start",
            "Sobe a fixture (MySQL/PHP) do exemplo versionado",
            options=(
                Option("no-docker", type="bool", help="Não sobe a fixture"),
                CONFIG_OPTION,
            ),
        ),
        "stop": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:stop",
            "Para a fixture",
            options=(
                Option("purge", type="bool", help="Remove os volumes"),
                CONFIG_OPTION,
            ),
        ),
        "prepare": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:prepare",
            "Monta a base de conhecimento do mapeamento",
            options=(
                Option("full", type="bool", help="Força a coleta completa"),
                Option("no-docker", type="bool", help="Não sobe a fixture"),
                CONFIG_OPTION,
            ),
        ),
        "config": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:config",
            "Mostra caminhos, ferramentas e perfil de stack",
            options=(CONFIG_OPTION,),
        ),
        "ask": SubCommand(
            "",
            f"{_HANDLERS}.ask:run",
            "Monta um prompt com o contexto pedido",
            options=(
                Option("question", required=True, metavar="texto"),
                Option(
                    "context",
                    metavar="lista",
                    help="map,brief,skeleton,db,code",
                ),
                Option("budget", type="int", metavar="tokens"),
                NO_CLIPBOARD_OPTION,
                CONFIG_OPTION,
            ),
        ),
        "hooks": SubCommand(
            "",
            f"{_HANDLERS}.hooks:run",
            "Hooks de git do workspace",
            actions=(
                Action("install", "Instala post-commit/post-merge"),
                Action("uninstall", "Remove os hooks"),
                Action("status", "Mostra o estado dos hooks"),
            ),
            options=(CONFIG_OPTION,),
            default_action="status",
        ),
        "runs": SubCommand(
            "",
            f"{_HANDLERS}.common:list_runs",
            "Últimas execuções registradas",
            options=(
                Option("last", type="int", default=10, metavar="N"),
                CONFIG_OPTION,
            ),
        ),
        "run": SubCommand(
            "<tarefa> [--chave valor ...]",
            f"{_HANDLERS}.common:run_task",
            description="Executa uma tarefa do catálogo do pack",
            passthrough=True,
        ),
        "tasks": SubCommand(
            "",
            f"{_HANDLERS}.common:list_tasks",
            description="Lista as tarefas do pack e as de core",
            options=(CONFIG_OPTION,),
        ),
        "prompt": SubCommand(
            "",
            f"{_HANDLERS}.common:render_prompt",
            description="Prompt do pack para o LLM",
            options=(NO_CLIPBOARD_OPTION, CONFIG_OPTION),
        ),
    },
)
