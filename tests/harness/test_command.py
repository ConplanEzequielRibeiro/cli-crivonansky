"""Testes do comando /harness (helpers de contexto e help)."""

import json
import sys
from types import SimpleNamespace

from commands.complements.harness_core import cli, packs
from commands.complements.harness_core.args import parse_run_args
from commands.complements.harness_core.task_types import TaskResult
from commands.packs.harness.handlers import ask as ask_handler
from core.packs.dispatch import PackCommand


def test_help_lists_lifecycle_and_contract_subcommands():
    text = PackCommand(packs.manifests()["harness"]).get_usage()

    for subcommand in (
        "install",
        "start",
        "stop",
        "prepare",
        "config",
        "run",
        "ask",
        "tasks",
        "runs",
        "hooks",
    ):
        assert subcommand in text
    for removed in ("exec", "patch-apply", "watch-clip", "state-save", "cli-list"):
        assert removed not in text


def test_start_forwards_no_docker_flag(monkeypatch):
    captured = {}

    def fake_start(**kwargs):
        captured.update(kwargs)
        return TaskResult(True, "ok")

    monkeypatch.setattr("commands.complements.harness.ops.start", fake_start)

    ok, data = cli.execute("harness", ["start", "--no-docker"])

    assert ok is True
    assert captured["no_docker"] is True
    assert data["summary"] == "ok"


def test_db_context_summarizes_schema_catalog(tmp_path):
    knowledge = tmp_path / "knowledge" / "db"
    knowledge.mkdir(parents=True)
    (knowledge / "schema-catalog.json").write_text(
        json.dumps(
            {
                "tables": [
                    {
                        "name": "tb_clientes",
                        "comment": "Clientes",
                        "columns": [
                            {"name": "id_cli", "type": "INT"},
                            {"name": "nome", "type": "VARCHAR(120)"},
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    text = ask_handler.db_context(SimpleNamespace(workspace=str(tmp_path)))

    assert "### tb_clientes" in text
    assert "Clientes" in text
    assert "id_cli INT" in text
    assert "nome VARCHAR(120)" in text


def test_db_context_reports_missing_catalog(tmp_path):
    text = ask_handler.db_context(SimpleNamespace(workspace=str(tmp_path)))

    assert "schema-catalog.json não encontrado" in text


def test_parse_run_args_accepts_no_clipboard():
    task, params, flags = parse_run_args(["code:skeleton", "--no-clipboard"])

    assert task == "code:skeleton"
    assert params == {}
    assert flags["no_clipboard"] is True


def test_single_no_clipboard_uses_stdout_sink(monkeypatch):
    captured = {}

    class FakeEngine:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def handle_block(self, raw, yes_allowed=True):
            return "ok", "success"

    monkeypatch.setattr(
        "commands.complements.harness_core.engine.HarnessEngine", FakeEngine
    )

    ok, _data = cli._single("harness", None, "code:skeleton", {}, no_clipboard=True)

    assert ok is True
    assert captured["sinks"] == ["stdout"]


def test_single_keeps_config_sinks_by_default(monkeypatch):
    captured = {}

    class FakeEngine:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def handle_block(self, raw, yes_allowed=True):
            return "ok", "success"

    monkeypatch.setattr(
        "commands.complements.harness_core.engine.HarnessEngine", FakeEngine
    )

    cli._single("harness", None, "code:skeleton", {})

    assert captured["sinks"] is None


def test_ask_no_clipboard_does_not_copy(monkeypatch, tmp_path):
    class FakeEngine:
        def __init__(self, **kwargs):
            self.config = {}
            self.workspace = str(tmp_path)

    monkeypatch.setattr(
        "commands.complements.harness_core.engine.HarnessEngine", FakeEngine
    )

    class Boom:
        @staticmethod
        def copy(_text):
            raise AssertionError("pyperclip.copy não deveria ser chamado")

    monkeypatch.setitem(sys.modules, "pyperclip", Boom)

    ok, data = ask_handler.ask(None, "pergunta?", " ", None, True)

    assert ok is True
    assert data["copied"] is False
