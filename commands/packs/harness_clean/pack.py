"""Pack ``/harness-clean``: limpeza de artefatos e de execuções antigas."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
    shortcut_sub,
)

TASKS = ("clean:artifacts", "clean:runs")


def _load_tasks() -> None:
    from commands.complements.harness_clean.tasks import clean  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness-clean",
    DESCRIPTION="Limpeza: artefatos regeráveis e execuções antigas",
    NAME="harness_clean",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=("clean:artifacts", "clean:runs"),
    LOAD_TASKS=_load_tasks,
    SUBS={
        # `runs` é o atalho de clean:runs; o histórico vira `history`.
        **capability_subs(runs="history"),
        "artifacts": shortcut_sub(
            "clean_artifacts",
            "[--scope <tipo>] [--dry-run] [--config <caminho>]",
            "Remove artefatos regeráveis (atalho de clean:artifacts)",
        ),
        "runs": shortcut_sub(
            "clean_runs",
            "[--days <N>] [--keep <N>] [--dry-run] [--config <caminho>]",
            "Remove execuções antigas (atalho de clean:runs)",
        ),
    },
)
