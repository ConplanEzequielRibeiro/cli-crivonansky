"""Contrato dos comandos por pack e do CLI comum (D3.10)."""

import yaml

from commands.complements.harness_core import cli, packs


def test_manifests_have_command_and_name():
    expected = {
        "harness": "harness",
        "harness_exec": "harness-exec",
        "harness_patch": "harness-patch",
        "harness_validate": "harness-validate",
        "harness_state": "harness-state",
        "harness_watch": "harness-watch",
        "harness_clean": "harness-clean",
        "harness_cli": "harness-cli",
    }
    manifests = packs.manifests()
    for pack_id, command in expected.items():
        assert manifests[pack_id].COMMAND == command
        assert manifests[pack_id].NAME == pack_id


def test_cli_tasks_counts_by_pack():
    ok, data = cli.execute("harness", ["tasks"])

    assert ok is True
    assert data["count"] == 23


def test_cli_tasks_exec_pack_counts():
    ok, data = cli.execute("harness_exec", ["tasks"])

    assert ok is True
    assert data["count"] == 7


def test_cli_rejects_unknown_subcommand():
    ok, data = cli.execute("harness_exec", ["nada"])

    assert ok is False
    assert "error" in data


def test_cli_shortcut_maps_to_task():
    ok, data = cli.execute("harness_state", ["list"])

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

    ok, data = cli.execute("harness_exec", ["tasks", "--config", str(path)])

    assert ok is False
    assert data["error"] == "plugin desabilitado"


def _legacy_config(tmp_path, enabled):
    (tmp_path / "repo").mkdir(exist_ok=True)
    config = {
        "workspace": str(tmp_path / "ws"),
        "legacy": {"repo_path": str(tmp_path / "repo")},
        "compat": {"forward_legacy": enabled},
    }
    path = tmp_path / f"harness-{enabled}.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return str(path)


def test_forward_legacy_routes_to_owner(tmp_path):
    path = _legacy_config(tmp_path, True)

    ok, data = cli.execute("harness", ["run", "state:list", "--config", path])

    assert ok is True
    assert data["status"] == "success"


def test_forward_legacy_can_be_disabled(tmp_path):
    path = _legacy_config(tmp_path, False)

    ok, data = cli.execute("harness", ["run", "state:list", "--config", path])

    assert ok is False
    assert data["status"] == "denied"


def test_prompt_per_pack():
    from commands.complements.harness_core import prompting

    text = prompting.render("harness_exec")

    assert "/harness-exec" in text
    assert "shell:run" in text
    assert "crivonansky" in text
