"""Manifesto dos packs do harness.

Extensão leve de :class:`core.packs.manifest.PackManifest` com os metadados que
o catálogo do harness consome (tarefas, negações do LLM, loader lazy e o extra
do prompt). O módulo só declara constantes — não importa handlers nem PyYAML,
para que ``core.packs.registry.discover()`` continue barato no boot.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from core.packs.args import Option
from core.packs.manifest import PackManifest, SubCommand

HANDLERS = "commands.packs.harness.handlers"
COMMON = f"{HANDLERS}.common"

CONFIG_OPTION = Option("config", metavar="caminho", help="harness.yaml alternativo")
YES_OPTION = Option("yes", type="bool", help="Aprova escritas sem perguntar")
DRY_RUN_OPTION = Option("dry-run", type="bool", help="Simula sem executar")
NO_CLIPBOARD_OPTION = Option("no-clipboard", type="bool", help="Não copia o resultado")


@dataclass(frozen=True)
class HarnessPackManifest(PackManifest):
    """Um pack do harness: manifesto do core + catálogo de tarefas."""

    NAME: str = ""
    TASKS: tuple[str, ...] = ()
    DEFAULT_LLM_DENIED: tuple[str, ...] = ()
    LOAD_TASKS: Callable[[], None] | None = None
    PROMPT_EXTRA: Callable[[dict], str] | None = None


def shortcut_sub(handler: str, usage: str, description: str) -> SubCommand:
    """Subcomando de atalho (``state list``) com tarefa fixa e argv crua."""
    return SubCommand(
        usage,
        f"{HANDLERS}.shortcuts:{handler}",
        description,
        passthrough=True,
    )


def capability_subs(*, runs: str | None = "runs") -> dict[str, SubCommand]:
    """Subcomandos comuns a todo pack de capacidade.

    ``runs`` controla o nome do histórico (``None`` remove); o ``/harness-clean``
    usa ``history`` porque ``runs`` já é o atalho de ``clean:runs``.
    """
    subs: dict[str, SubCommand] = {
        "run": SubCommand(
            "<tarefa> [--chave valor ...]",
            f"{COMMON}:run_task",
            description="Executa uma tarefa do catálogo do pack",
            passthrough=True,
        ),
        "exec": SubCommand(
            "",
            f"{COMMON}:exec_blocks",
            description="Executa blocos ```crivonansky``` (clipboard, arquivo ou stdin)",
            options=(
                Option("clip", type="bool", help="Lê o clipboard (padrão)"),
                Option("file", metavar="caminho", help="Lê o bloco de um arquivo"),
                Option("stdin", type="bool", help="Lê o bloco da entrada padrão"),
                YES_OPTION,
                DRY_RUN_OPTION,
                NO_CLIPBOARD_OPTION,
                CONFIG_OPTION,
            ),
        ),
        "tasks": SubCommand(
            "",
            f"{COMMON}:list_tasks",
            description="Lista as tarefas do pack e as de core",
            options=(CONFIG_OPTION,),
        ),
        "prompt": SubCommand(
            "",
            f"{COMMON}:render_prompt",
            description="Prompt do pack para o LLM",
            options=(NO_CLIPBOARD_OPTION, CONFIG_OPTION),
        ),
        "env-check": SubCommand(
            "",
            f"{COMMON}:env_check",
            description="Verifica o ambiente do harness",
            options=(CONFIG_OPTION,),
        ),
    }
    if runs:
        subs[runs] = SubCommand(
            "",
            f"{COMMON}:list_runs",
            description="Últimas execuções registradas",
            options=(
                Option("last", type="int", default=10, metavar="N"),
                CONFIG_OPTION,
            ),
        )
    return subs
