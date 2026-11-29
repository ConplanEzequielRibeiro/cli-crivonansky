"""Contrato do pack único ``/harness`` e das capacidades (F4)."""

import yaml

from commands.complements.harness_core import cli, packs


def test_only_harness_is_a_manifest():
    manifests = packs.manifests()

    assert set(manifests) == {"harness"}
    assert manifests["harness"].COMMAND == "harness"
    assert manifests["harness"].NAME == "harness"


def test_capabilities_keep_legacy_names_and_commands():
    expected = {
        "harness_exec": "harness-exec",
        "harness_patch": "harness-patch",
        "harness_validate": "harness-validate",
        "harness_state": "harness-state",
        "harness_watch": "harness-watch",
        "harness_clean": "harness-clean",
        "harness_cli": "harness-cli",
    }
    for name, command in expected.items():
        assert packs.BY_NAME[name].COMMAND == command
        assert packs.pack_label(name) == command
        assert packs.pack_command(name) == "harness"


def test_cli_tasks_lists_the_whole_catalog():
    ok, data = cli.execute("harness", ["tasks"])

    assert ok is True
    assert data["count"] == 41


def test_cli_tasks_capability_counts():
    ok, data = cli.execute("harness", ["tasks", "--capability", "exec"])

    assert ok is True
    assert data["count"] == 7


def test_cli_tasks_unknown_capability():
    ok, data = cli.execute("harness", ["tasks", "--capability", "nada"])

    assert ok is False
    assert data["kind"] == "invalid_value"


def test_cli_rejects_unknown_subcommand():
    ok, data = cli.execute("harness", ["nada"])

    assert ok is False
    assert "error" in data


def test_cli_shortcut_maps_to_task():
    ok, data = cli.execute("harness", ["state-list"])

    assert ok is True
    assert data["status"] == "success"


def test_cli_respects_plugins_enabled_false(tmp_path):
    (tmp_path / "repo").mkdir()
    config = {
        "workspace": str(tmp_path / "ws"),
        "legacy": {"repo_path": str(tmp_path / "repo")},
        "plugins": {"exec": {"enabled": False}},
    }
    path = tmp_path / "harness.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")

    ok, data = cli.execute(
        "harness", ["tasks", "--capability", "exec", "--config", str(path)]
    )

    assert ok is False
    assert data["error"] == "plugin desabilitado"


def _config(tmp_path, **extra):
    (tmp_path / "repo").mkdir(exist_ok=True)
    config = {
        "workspace": str(tmp_path / "ws"),
        "legacy": {"repo_path": str(tmp_path / "repo")},
        "output": {"default_sinks": ["stdout"]},
        "policy": {},
    }
    config.update(extra)
    path = tmp_path / "harness.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return str(path)


def test_run_reaches_any_capability(tmp_path):
    path = _config(tmp_path)

    ok, data = cli.execute("harness", ["run", "state:list", "--config", path])

    assert ok is True
    assert data["status"] == "success"


def test_run_refuses_disabled_capability(tmp_path):
    path = _config(tmp_path, plugins={"state": {"enabled": False}})

    ok, data = cli.execute("harness", ["run", "state:list", "--config", path])

    assert ok is False
    assert data["error"] == "plugin desabilitado"


def test_prompt_per_capability():
    from commands.complements.harness_core import prompting

    text = prompting.render("exec")

    assert "/harness" in text
    assert "shell:run" in text
    assert "--capability exec" in text
    assert "crivonansky" in text
