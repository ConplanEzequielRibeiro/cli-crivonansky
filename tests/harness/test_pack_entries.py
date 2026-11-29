"""Guardas do pack único de mapeamento (/harness).

- não existe comando solto em ``commands/harness*.py``;
- só ``/harness`` é descoberto e o manifesto é ``HarnessPackManifest``;
- subcomandos de execução/patch/watch/estado/cli/limpeza não existem;
- ``run`` é ``passthrough``; o mapa de donos cobre 15 tarefas + 2 de core.
"""

import os

from commands.complements.harness_core import packs
from commands.complements.harness_core.pack_manifest import HarnessPackManifest
from core.packs.registry import discover

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(ROOT, "commands")


def test_no_loose_harness_commands():
    loose = [
        name
        for name in os.listdir(COMMANDS)
        if name.startswith("harness") and name.endswith(".py")
    ]
    assert loose == []


def test_only_the_harness_pack_is_discovered():
    found = {
        folder: manifest
        for folder, manifest in discover()
        if isinstance(manifest, HarnessPackManifest)
    }

    assert set(found) == {"harness"}
    manifest = found["harness"]
    assert manifest.NAME == "harness"
    assert manifest.LOAD_TASKS is not None


def test_mapping_owns_lifecycle_context_and_reports():
    subs = set(packs.harness_manifest().SUBS)

    assert {
        "install",
        "start",
        "stop",
        "prepare",
        "config",
        "ask",
        "hooks",
        "runs",
        "run",
        "tasks",
        "prompt",
    } <= subs
    for removed in (
        "exec",
        "patch-apply",
        "watch-clip",
        "watch-downloads",
        "state-save",
        "state-load",
        "state-list",
        "clean-artifacts",
        "clean-runs",
        "cli-list",
    ):
        assert removed not in subs


def test_run_is_passthrough_with_free_usage():
    spec = packs.harness_manifest().SUBS["run"]

    assert spec.passthrough is True
    assert spec.usage


def test_no_capability_option():
    for spec in packs.harness_manifest().SUBS.values():
        assert all(option.name != "capability" for option in spec.options)


def test_owner_map_covers_every_mapping_task():
    owner = packs.owner_map()
    expected = set(packs.harness_manifest().TASKS) | set(packs.CORE_TASKS)

    assert set(owner) == expected
    assert len(owner) == 17


def test_load_pack_uses_the_manifest_loader():
    from commands.complements.harness_core import catalog

    catalog.load_pack("harness")

    assert catalog.get_task("code:search") is not None
    assert catalog.get_task("shell:run") is None


def test_plugin_switch():
    assert packs.is_enabled({}, "harness")
    assert packs.is_enabled({"plugins": {"harness": {"enabled": False}}}, "harness") is False
