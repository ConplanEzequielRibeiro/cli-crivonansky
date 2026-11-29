"""Pack ``/harness-watch``: monitores de clipboard e de downloads."""

from __future__ import annotations

from commands.complements.harness_core.pack_manifest import (
    HarnessPackManifest,
    capability_subs,
    shortcut_sub,
)

TASKS = ("watch:clip", "watch:downloads")


def _load_tasks() -> None:
    from commands.complements.harness_watch.tasks import watch  # noqa: F401


PACK = HarnessPackManifest(
    COMMAND="harness-watch",
    DESCRIPTION="Monitores: clipboard e pasta de downloads",
    NAME="harness_watch",
    TASKS=TASKS,
    DEFAULT_LLM_DENIED=("watch:clip", "watch:downloads"),
    LOAD_TASKS=_load_tasks,
    SUBS={
        **capability_subs(),
        "clip": shortcut_sub(
            "watch_clip",
            "[--interval-ms <N>] [--max-blocks <N>] [--stop] [--config <caminho>]",
            "Monitora o clipboard (atalho de watch:clip)",
        ),
        "downloads": shortcut_sub(
            "watch_downloads",
            "[--path <pasta>] [--branch <nome>] [--stop] [--config <caminho>]",
            "Monitora a pasta de downloads (atalho de watch:downloads)",
        ),
    },
)
