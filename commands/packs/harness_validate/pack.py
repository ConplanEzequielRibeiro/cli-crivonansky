"""Pack ``/harness-validate``: pipelines de validação do harness.yaml."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
)

TASKS = ("test:run", "verify", "lint")


def _load_tasks() -> None:
    from commands.complements.harness_validate.tasks import pipelines  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness-validate",
    DESCRIPTION="Validação: pipelines test:run, verify e lint",
    NAME="harness_validate",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=(),
    LOAD_TASKS=_load_tasks,
    SUBS=capability_subs(),
)
