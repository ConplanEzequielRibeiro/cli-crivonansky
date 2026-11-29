"""Pack ``/harness-cli``: executa comandos da CLI com política e redact."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
    shortcut_sub,
)

TASKS = ("cli:run", "cli:list")


def _load_tasks() -> None:
    from commands.complements.harness_cli.tasks import cli  # noqa: F401


def _prompt_extra(config: dict) -> str:
    from commands.complements.harness_cli.tasks.cli import prompt_text

    return prompt_text(config or {})


PACK = HarnessPackManifest(
    COMMAND="harness-cli",
    DESCRIPTION="CLI: executa comandos do Crivonansky com política, confirmação e redact",
    NAME="harness_cli",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=(),
    LOAD_TASKS=_load_tasks,
    PROMPT_EXTRA=_prompt_extra,
    SUBS={
        **capability_subs(),
        "list": shortcut_sub(
            "cli_list",
            "[--filter <texto>] [--config <caminho>]",
            "Lista comandos e classificações (atalho de cli:list)",
        ),
    },
)
