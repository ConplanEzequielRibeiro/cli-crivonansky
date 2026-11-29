"""Pack ``/harness-patch``: aplicação de diff preservando encoding/CRLF/BOM."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
    shortcut_sub,
)

TASKS = ("patch:apply",)


def _load_tasks() -> None:
    from commands.complements.harness_patch.tasks import patch  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness-patch",
    DESCRIPTION="Patch: aplicação de diff preservando encoding/CRLF/BOM",
    NAME="harness_patch",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=("patch:apply",),
    LOAD_TASKS=_load_tasks,
    SUBS={
        **capability_subs(),
        "apply": shortcut_sub(
            "patch_apply",
            "[--diff <arquivo>] [--config <caminho>]",
            "Aplica um diff (atalho de patch:apply)",
        ),
    },
)
