"""Guardas da promoção do harness a um pack único (F4).

- não existe comando solto em ``commands/harness*.py``;
- só ``/harness`` é descoberto; as capacidades são metadados;
- ``run`` é ``passthrough``; ``--capability`` escopa exec/tasks/prompt;
- o mapa de donos continua cobrindo as 41 tarefas + core.
"""

import os

from commands.complements.harness_core import packs
from commands.complements.harness_core.capabilities import CAPABILITIES
from commands.complements.harness_core.pack_manifest import HarnessPackManifest
from core.packs.registry import discover

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(ROOT, "commands")

CAPABILITY_NAMES = {capability.NAME for capability in CAPABILITIES}
CAPABILITY_KEYS = {capability.KEY for capability in CAPABILITIES}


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


def test_capabilities_keep_tasks_and_denials():
    assert CAPABILITY_NAMES == {
        "harness_exec",
        "harness_patch",
        "harness_validate",
        "harness_state",
        "harness_watch",
        "harness_clean",
        "harness_cli",
    }
    for capability in CAPABILITIES:
        assert capability.TASKS
        assert capability.KEY in CAPABILITY_KEYS


def test_harness_owns_lifecycle_context_and_shortcuts():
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
        "exec",
        "tasks",
        "prompt",
        "state-save",
        "state-load",
        "state-list",
        "patch-apply",
        "watch-clip",
        "watch-downloads",
        "clean-artifacts",
        "clean-runs",
        "cli-list",
    } <= subs
    assert "preprocess" not in subs
    assert "env-check" not in subs


def test_run_is_passthrough_with_free_usage():
    spec = packs.harness_manifest().SUBS["run"]

    assert spec.passthrough is True
    assert spec.usage


def test_capability_option_scopes_exec_tasks_and_prompt():
    subs = packs.harness_manifest().SUBS

    for name in ("exec", "tasks", "prompt"):
        option = next(o for o in subs[name].options if o.name == "capability")
        assert option.choices == tuple(capability.KEY for capability in CAPABILITIES)


def test_policy_targets_cover_harness_and_capabilities():
    targets = dict(packs.policy_targets())

    assert set(targets) == {"harness"} | CAPABILITY_NAMES
    assert targets["harness_exec"].DEFAULT_LLM_DENIED == (
        "shell:run",
        "py:run",
        "docker:exec",
        "git:run",
    )


def test_owner_map_covers_every_capability_task():
    owner = packs.owner_map()
    expected = {
        task for capability in CAPABILITIES for task in capability.TASKS
    }
    expected |= set(packs.harness_manifest().TASKS)
    expected |= {"env:check", "prompt"}

    assert set(owner) == expected
    assert len(owner) == 41


def test_load_pack_uses_the_manifest_loader():
    from commands.complements.harness_core import catalog

    catalog.load_pack("harness")

    assert catalog.get_task("shell:run") is not None


def test_legacy_and_new_plugin_switches():
    assert packs.is_enabled({}, "harness_exec")
    assert packs.is_enabled({"plugins": {"exec": {"enabled": False}}}, "harness_exec") is False
    assert not packs.is_enabled(
        {"plugins": {"harness": {"capabilities": {"exec": {"enabled": False}}}}},
        "harness_exec",
    )
