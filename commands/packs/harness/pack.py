"""Pack ``/harness``: mapeamento, contexto e ciclo de vida."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    CONFIG_OPTION,
    NO_CLIPBOARD_OPTION,
    HarnessPackManifest,
    capability_subs,
    shortcut_sub,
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
    "docs:import",
    "rag:serve",
    "rag:sync",
    "rag:search",
    "context:pack",
    "file:read",
    "knowledge:verify",
    "audit:removal",
    "audit:verify",
    "graph:stats",
    "graph:export",
)


def _load_tasks() -> None:
    from commands.complements.harness.tasks import (  # noqa: F401
        audit,
        brief,
        db,
        docs,
        env,
        file,
        graph,
        jit,
        knowledge,
        links,
        prompt,
        rag,
        rag_serve,
        skeleton,
    )
    from commands.complements.harness_clean.tasks import clean  # noqa: F401
    from commands.complements.harness_cli.tasks import cli  # noqa: F401
    from commands.complements.harness_exec.tasks import docker, git, shell  # noqa: F401
    from commands.complements.harness_patch.tasks import patch  # noqa: F401
    from commands.complements.harness_state.tasks import state  # noqa: F401
    from commands.complements.harness_validate.tasks import pipelines  # noqa: F401
    from commands.complements.harness_watch.tasks import watch  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness",
    DESCRIPTION="Mapeamento: código, banco, documentação/RAG e contexto",
    NAME="harness",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=(),
    LOAD_TASKS=_load_tasks,
    EXTRAS=("pyyaml", "sqlglot", "ast-grep-py"),
    SUBS={
        "install": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:install",
            "Instala o plugin (venv, config e RAG opcional)",
            options=(
                Option("force", type="bool", help="Regenera o harness.yaml"),
                Option("skip-docker", type="bool", help="Instala sem Docker"),
                Option("check-only", type="bool", help="Só valida pré-requisitos"),
                Option("python", metavar="caminho", help="Interpretador do venv"),
                Option("with-rag", type="bool", help="Clona e instala o RAG"),
                CONFIG_OPTION,
            ),
        ),
        "start": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:start",
            "Sobe a fixture (MySQL/PHP) e, opcionalmente, o RAG",
            options=(
                Option("rag", type="bool", help="Sobe também a API do RAG"),
                Option("no-docker", type="bool", help="Não sobe a fixture"),
                CONFIG_OPTION,
            ),
        ),
        "stop": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:stop",
            "Para a fixture (e o RAG, se estiver no ar)",
            options=(
                Option("purge", type="bool", help="Remove os volumes"),
                CONFIG_OPTION,
            ),
        ),
        "prepare": SubCommand(
            "",
            f"{_HANDLERS}.lifecycle:prepare",
            "Sobe a fixture e monta a base de conhecimento",
            options=(
                Option("full", type="bool", help="Força a coleta completa"),
                Option("sync", type="bool", help="Sincroniza o RAG ao final"),
                Option("rag", type="bool", help="Sincroniza o RAG ao final"),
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
                    help="map,db,code,docs,rag,skeleton",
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
        "state-save": shortcut_sub(
            "state_save",
            "[--content <bloco> | --file <caminho> | --clip] [--config <caminho>]",
            "Salva o estado da tarefa (atalho de state:save)",
        ),
        "state-load": shortcut_sub(
            "state_load",
            "[<nome> | --last] [--config <caminho>]",
            "Carrega o estado (atalho de state:load)",
        ),
        "state-list": shortcut_sub(
            "state_list",
            "[--config <caminho>]",
            "Lista os estados salvos (atalho de state:list)",
        ),
        "patch-apply": shortcut_sub(
            "patch_apply",
            "[--diff <arquivo>] [--config <caminho>]",
            "Aplica um diff (atalho de patch:apply)",
        ),
        "watch-clip": shortcut_sub(
            "watch_clip",
            "[--interval-ms <N>] [--max-blocks <N>] [--stop] [--config <caminho>]",
            "Monitora o clipboard (atalho de watch:clip)",
        ),
        "watch-downloads": shortcut_sub(
            "watch_downloads",
            "[--path <pasta>] [--branch <nome>] [--stop] [--config <caminho>]",
            "Monitora a pasta de downloads (atalho de watch:downloads)",
        ),
        "clean-artifacts": shortcut_sub(
            "clean_artifacts",
            "[--scope <tipo>] [--dry-run] [--config <caminho>]",
            "Remove artefatos regeráveis (atalho de clean:artifacts)",
        ),
        "clean-runs": shortcut_sub(
            "clean_runs",
            "[--days <N>] [--keep <N>] [--dry-run] [--config <caminho>]",
            "Remove execuções antigas (atalho de clean:runs)",
        ),
        "cli-list": shortcut_sub(
            "cli_list",
            "[--filter <texto>] [--config <caminho>]",
            "Lista comandos e classificações (atalho de cli:list)",
        ),
        **capability_subs(),
    },
)
