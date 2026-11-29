"""Pack harness_cli: registro, comando, prompt e rotas existentes (T02, T08, T09)."""

import yaml

from commands.complements.harness_cli.tasks import cli as cli_tasks
from commands.complements.harness_core import cli, packs, prompting
from commands.complements.harness_core.engine import HarnessEngine
from core.command import Command
from core.executor import CommandExecutor
from core.registry import CommandRegistry


class _Echo(Command):
    name = "meu-eco"
    description = "Eco de teste"

    def execute(self, args):
        print("oi")
        return True, None


def _fake_executor():
    registry = CommandRegistry()
    command = _Echo()
    command.context = None
    registry.register("/meu-eco", command)
    registry.register("/help", _Echo())
    return CommandExecutor(registry)


def _config(tmp_path, **extra):
    (tmp_path / "repo").mkdir(exist_ok=True)
    config = {
        "workspace": str(tmp_path / "ws"),
        "legacy": {"repo_path": str(tmp_path / "repo")},
        "output": {"default_sinks": ["stdout"]},
        "policy": {},
    }
    config.update(extra)
    return config


def test_manifest_and_owner():
    assert packs.owner_of("cli:run") == "harness_cli"
    assert packs.owner_of("cli:list") == "harness_cli"
    assert packs.pack_command("harness_cli") == "harness"
    assert packs.pack_label("harness_cli") == "harness-cli"
    assert packs.config_key("harness_cli") == "cli"
    assert packs.pack_tasks("harness_cli") == ["cli:run", "cli:list"]


def test_command_declares_pack_and_name():
    capability = packs.BY_NAME["harness_cli"]

    assert capability.COMMAND == "harness-cli"
    assert capability.NAME == "harness_cli"
    assert packs.harness_manifest().COMMAND == "harness"


def test_tasks_subcommand_lists_pack_and_core_tasks():
    ok, data = cli.execute("harness", ["tasks", "--capability", "cli"])

    assert ok is True
    assert data["count"] == 4


def test_list_shortcut_maps_to_cli_list(tmp_path, monkeypatch):
    monkeypatch.setattr(cli_tasks, "build_executor", _fake_executor)
    path = tmp_path / "harness.yaml"
    path.write_text(yaml.safe_dump(_config(tmp_path)), encoding="utf-8")

    ok, data = cli.execute(
        "harness", ["cli-list", "--config", str(path), "--no-clipboard"]
    )

    assert ok is True
    assert data["status"] == "success"


def test_disabled_pack_is_refused(tmp_path):
    path = tmp_path / "harness.yaml"
    path.write_text(
        yaml.safe_dump(_config(tmp_path, plugins={"cli": {"enabled": False}})),
        encoding="utf-8",
    )

    ok, data = cli.execute(
        "harness", ["tasks", "--capability", "cli", "--config", str(path)]
    )

    assert ok is False
    assert data["error"] == "plugin desabilitado"


def test_run_subcommand_executes_cli_run(tmp_path, monkeypatch):
    monkeypatch.setattr(cli_tasks, "build_executor", _fake_executor)
    path = tmp_path / "harness.yaml"
    path.write_text(yaml.safe_dump(_config(tmp_path)), encoding="utf-8")

    ok, data = cli.execute(
        "harness",
        ["run", "cli:run", "--command", "/help", "--config", str(path), "--no-clipboard"],
    )

    assert ok is True
    assert data["status"] == "success"


def test_pack_prompt_lists_commands_and_explains_allow_destructive(monkeypatch):
    monkeypatch.setattr(cli_tasks, "build_executor", _fake_executor)
    config = {"cli": {"commands": {"/meu-eco": "read"}}}

    text = prompting.render("cli", config)

    assert "/harness" in text
    assert "--capability cli" in text
    assert "`/meu-eco` (read)" in text
    assert "allow_destructive: true" in text
    assert "cli:run" in text


def test_pack_prompt_hides_denied_commands(monkeypatch):
    def build():
        executor = _fake_executor()
        extra = _Echo()
        extra.context = None
        executor.registry.register("/harness-exec", extra)
        return executor

    monkeypatch.setattr(cli_tasks, "build_executor", build)

    text = prompting.render("cli", {})

    assert "/harness-exec`" not in text


def test_other_pack_prompts_are_unchanged():
    text = prompting.render("state", {})

    assert "allow_destructive" not in text
    assert text == prompting.render("state")


def test_engine_without_pack_runs_cli_run(tmp_path, monkeypatch):
    """O caminho do watch:clip usa um engine sem pack: qualquer tarefa é aceita."""
    monkeypatch.setattr(cli_tasks, "build_executor", _fake_executor)
    config = _config(tmp_path, cli={"commands": {"/meu-eco": "read"}})
    engine = HarnessEngine(config=config, interactive=False)

    text, status = engine.handle_text(
        "```crivonansky\nharness: 1\ntask: cli:run\nparams: {command: /meu-eco}\n```\n",
        origin="llm",
    )[0][0].values()

    assert status == "success"
    assert "oi" in text


def test_mcp_routes_cli_run_to_its_command_and_requires_write(monkeypatch):
    import mcp_server

    assert mcp_server._command_for("cli:run") == "harness"

    monkeypatch.setattr(mcp_server, "ALLOW_WRITE", False)
    monkeypatch.setattr(
        mcp_server,
        "_catalog",
        lambda: {"cli:run": {"intent": "write", "description": "", "required": [], "optional": []}},
    )

    message, is_error = mcp_server.tool_run({"task": "cli:run", "params": {"command": "/help"}})

    assert is_error is True
    assert "CRIVONANSKY_ALLOW_WRITE=1" in message
