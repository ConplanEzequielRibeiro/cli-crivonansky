"""Guardas da promoção do harness a packs (F3).

- não existe mais comando solto em ``commands/harness*.py``;
- os 8 packs são descobertos pelo registry do core;
- ``run`` é ``passthrough`` e os packs de capacidade compartilham o contrato;
- o atalho ``clean runs`` e o histórico ``history`` convivem.
"""

import os

from commands.complements.harness_core.pack_manifest import HarnessPackManifest
from commands.complements.harness_core.packs import manifests, owner_map
from core.packs.registry import discover

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(ROOT, "commands")

PACK_IDS = {
    "harness",
    "harness_exec",
    "harness_patch",
    "harness_validate",
    "harness_state",
    "harness_watch",
    "harness_clean",
    "harness_cli",
}
CAPABILITY = {"run", "exec", "tasks", "runs", "prompt", "env-check"}


def test_no_loose_harness_commands():
    loose = [
        name
        for name in os.listdir(COMMANDS)
        if name.startswith("harness") and name.endswith(".py")
    ]
    assert loose == []


def test_eight_harness_packs_are_discovered():
    found = {
        folder: manifest
        for folder, manifest in discover()
        if isinstance(manifest, HarnessPackManifest)
    }

    assert set(found) == PACK_IDS
    for folder, manifest in found.items():
        assert manifest.NAME == folder
        assert manifest.TASKS
        assert manifest.LOAD_TASKS is not None


def test_harness_owns_lifecycle_and_context():
    subs = set(manifests()["harness"].SUBS)

    assert {
        "install",
        "start",
        "stop",
        "prepare",
        "preprocess",
        "config",
        "ask",
        "hooks",
    } <= subs


def test_run_is_passthrough_with_free_usage():
    for pack_id, manifest in manifests().items():
        spec = manifest.SUBS["run"]
        assert spec.passthrough is True, pack_id
        assert spec.usage, pack_id


def test_capability_packs_share_the_common_subs():
    for pack_id, manifest in manifests().items():
        if pack_id == "harness":
            continue
        assert CAPABILITY <= set(manifest.SUBS), pack_id


def test_clean_keeps_runs_shortcut_and_history():
    subs = manifests()["harness_clean"].SUBS

    assert subs["runs"].target.endswith(":clean_runs")
    assert subs["history"].target.endswith(":list_runs")


def test_owner_map_covers_every_manifest_task():
    owner = owner_map()
    expected = {
        task for manifest in manifests().values() for task in manifest.TASKS
    }
    expected |= {"env:check", "prompt"}

    assert set(owner) == expected
    assert len(owner) == 41


def test_load_pack_uses_the_manifest_loader():
    from commands.complements.harness_core import catalog

    catalog.load_pack("harness_exec")

    assert catalog.get_task("shell:run") is not None
