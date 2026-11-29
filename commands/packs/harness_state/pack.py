"""Pack ``/harness-state``: estado de tarefa entre conversas."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
    shortcut_sub,
)

TASKS = ("state:save", "state:load", "state:list")


def _load_tasks() -> None:
    from commands.complements.harness_state.tasks import state  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness-state",
    DESCRIPTION="Estado: continuidade de tarefa entre conversas",
    NAME="harness_state",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=(),
    LOAD_TASKS=_load_tasks,
    SUBS={
        **capability_subs(),
        "save": shortcut_sub(
            "state_save",
            "[--content <bloco> | --file <caminho> | --clip] [--config <caminho>]",
            "Salva o estado da tarefa (atalho de state:save)",
        ),
        "load": shortcut_sub(
            "state_load",
            "[<nome> | --last] [--config <caminho>]",
            "Carrega o estado (atalho de state:load)",
        ),
        "list": shortcut_sub(
            "state_list",
            "[--config <caminho>]",
            "Lista os estados salvos (atalho de state:list)",
        ),
    },
)
