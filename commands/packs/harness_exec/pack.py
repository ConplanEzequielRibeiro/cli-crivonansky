"""Pack ``/harness-exec``: execução (shell, Python, Docker, git e logs)."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
)

TASKS = ("shell:run", "py:run", "docker:exec", "logs:tail", "git:run")


def _load_tasks() -> None:
    from commands.complements.harness_exec.tasks import docker, git, shell  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness-exec",
    DESCRIPTION="Execução: shell, Python, Docker, git e logs",
    NAME="harness_exec",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=("shell:run", "py:run", "docker:exec", "git:run"),
    LOAD_TASKS=_load_tasks,
    SUBS=capability_subs(),
)
