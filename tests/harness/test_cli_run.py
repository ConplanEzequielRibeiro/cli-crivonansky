"""cli:run e cli:list pelo engine real, com comandos falsos num executor de teste."""

import time

import pytest
import yaml

from commands.complements.harness_core import engine as engine_module
from commands.complements.harness_core.engine import HarnessEngine
from commands.complements.harness_cli.tasks import cli as cli_tasks
from core import result_block
from core.command import Command
from core.executor import CommandExecutor
from core.registry import CommandRegistry


class _Fake(Command):
    def __init__(self, name, description, fn):
        super().__init__()
        self.name = name
        self.description = description
        self._fn = fn
        self.calls = []

    def execute(self, args):
        self.calls.append(list(args))
        return self._fn(args)


def _ok(args):
    print("[green]oi[/green] mundo")
    return True, {"count": 1}


def _fail(args):
    print("antes de falhar")
    return False, {"error": "deu ruim"}


def _boom(args):
    print("saída parcial")
    raise RuntimeError("explodiu")


def _slow(args):
    time.sleep(0.6)
    return True, None


def _pii(args):
    print("CPF 111.444.777-35 e contato fulano@example.com")
    return True, None


def _fences(args):
    print("antes\n```php\necho 1;\n```\ndepois")
    return True, None


def _incompatible(args):
    print("conflito")
    return True, {"status": "incompativel"}


def _nested(args):
    block, _ = result_block.format_result(
        "c-1", "help", "success", 0, 1, "ajuda de 3 comando(s)", "linha A\nlinha B\n", [], 1000
    )
    print(block)
    return True, {"count": 3}


@pytest.fixture
def fakes(monkeypatch, tmp_path):
    made_file = tmp_path / "saida.zip"

    def _file(args):
        made_file.write_text("zip", encoding="utf-8")
        return True, {"file": str(made_file), "zip": str(made_file)}

    commands = {
        "/meu-eco": _Fake("meu-eco", "Eco de teste", _ok),
        "/meu-erro": _Fake("meu-erro", "Falha", _fail),
        "/meu-boom": _Fake("meu-boom", "Exceção", _boom),
        "/meu-lento": _Fake("meu-lento", "Lento", _slow),
        "/meu-pii": _Fake("meu-pii", "Imprime dados pessoais", _pii),
        "/meu-md": _Fake("meu-md", "Imprime cercas", _fences),
        "/meu-status": _Fake("meu-status", "Devolve status", _incompatible),
        "/meu-zip": _Fake("meu-zip", "Gera arquivo", _file),
        "/meu-ajuda": _Fake("meu-ajuda", "Imprime um result", _nested),
        "/meu-apagar": _Fake("meu-apagar", "Destrutivo", _ok),
    }

    def build():
        registry = CommandRegistry()
        executor = CommandExecutor(registry)
        for name, command in commands.items():
            command.context = None
            registry.register(name, command)
        return executor

    monkeypatch.setattr(cli_tasks, "build_executor", build)
    return commands


@pytest.fixture(autouse=True)
def _reset_confirm():
    yield
    engine_module.set_confirm_handler(None)


def _config(tmp_path, commands=None, **cli):
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    node = dict(cli)
    node["commands"] = {
        "/meu-eco": "read",
        "/meu-erro": "read",
        "/meu-boom": "read",
        "/meu-lento": "read",
        "/meu-pii": "read",
        "/meu-md": "read",
        "/meu-status": "read",
        "/meu-zip": "write",
        "/meu-ajuda": "read",
        "/meu-apagar": "destructive",
    }
    node["commands"].update(commands or {})
    return {
        "workspace": str(tmp_path / "ws"),
        "legacy": {"repo_path": str(repo)},
        "output": {"default_sinks": ["stdout"], "max_chars": {"clipboard": 4000}},
        "policy": {},
        "cli": node,
    }


def _block(task, **params):
    return yaml.safe_dump({"harness": 1, "task": task, "params": params}, allow_unicode=True)


def _engine(tmp_path, interactive=True, **kwargs):
    return HarnessEngine(
        config=_config(tmp_path, **kwargs), interactive=interactive, pack="harness_cli"
    )


def _confirm(answer):
    asked = []

    def handler(task, params, preview):
        asked.append((task, params, preview))
        return answer

    engine_module.set_confirm_handler(handler)
    return asked


def test_read_command_runs_without_confirmation(tmp_path, fakes):
    asked = _confirm(True)

    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-eco --a 1"))

    assert status == "success"
    assert asked == []
    assert fakes["/meu-eco"].calls == [["--a", "1"]]
    assert 'summary: "/meu-eco concluído"' in text
    assert "oi mundo" in text and "[green]" not in text
    assert '"count": 1' in text


def test_write_command_asks_and_runs_when_confirmed(tmp_path, fakes):
    asked = _confirm(True)

    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-zip --files a"))

    assert status == "success"
    assert len(asked) == 1
    assert "classificação: write (harness.yaml)" in asked[0][2]
    assert fakes["/meu-zip"].calls == [["--files", "a"]]


def test_write_command_refused_by_user_is_denied_and_not_run(tmp_path, fakes):
    asked = _confirm(False)

    _text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-zip"))

    assert status == "denied"
    assert len(asked) == 1
    assert fakes["/meu-zip"].calls == []


def test_unknown_to_yaml_command_is_treated_as_write(tmp_path, fakes, monkeypatch):
    from commands.complements.harness_cli.tasks import cli as module

    extra = _Fake("novo-plugin", "Plugin novo", _ok)
    original = module.build_executor

    def build():
        executor = original()
        extra.context = None
        executor.registry.register("/novo-plugin", extra)
        return executor

    monkeypatch.setattr(module, "build_executor", build)
    asked = _confirm(True)

    _text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/novo-plugin"))

    assert status == "success"
    assert len(asked) == 1


@pytest.mark.parametrize("origin_user", [False, True])
def test_harness_commands_are_never_run(tmp_path, fakes, origin_user):
    asked = _confirm(True)
    engine = _engine(tmp_path)

    text, status = engine.handle_block(
        _block("cli:run", command="/harness-exec run shell:run --command dir"),
        yes_allowed=origin_user,
    )

    assert status == "denied"
    assert "comando do harness" in text
    assert asked == []


def test_denied_builtin_is_refused_without_confirmation(tmp_path, fakes):
    asked = _confirm(True)

    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/llm send --prompt x"))

    assert status == "denied"
    assert "cli.commands" in text
    assert asked == []


def test_destructive_needs_allow_destructive_and_confirmation(tmp_path, fakes):
    asked = _confirm(True)
    engine = _engine(tmp_path)

    text, status = engine.handle_block(_block("cli:run", command="/meu-apagar"))
    assert status == "denied"
    assert "allow_destructive: true" in text
    assert asked == [] and fakes["/meu-apagar"].calls == []

    _text, status = engine.handle_block(
        _block("cli:run", command="/meu-apagar", allow_destructive=True)
    )
    assert status == "success"
    assert len(asked) == 1
    assert fakes["/meu-apagar"].calls == [[]]


def test_destructive_with_flag_but_user_says_no(tmp_path, fakes):
    _confirm(False)

    _text, status = _engine(tmp_path).handle_block(
        _block("cli:run", command="/meu-apagar", allow_destructive=True)
    )

    assert status == "denied"
    assert fakes["/meu-apagar"].calls == []


def test_yes_from_user_skips_confirmation_but_not_allow_destructive(tmp_path, fakes):
    asked = _confirm(False)
    engine = HarnessEngine(
        config=_config(tmp_path), interactive=True, yes=True, pack="harness_cli"
    )

    _text, refused = engine.handle_block(_block("cli:run", command="/meu-apagar"), yes_allowed=True)
    _text, allowed = engine.handle_block(
        _block("cli:run", command="/meu-apagar", allow_destructive=True), yes_allowed=True
    )

    assert refused == "denied"
    assert allowed == "success"
    assert asked == []


def test_block_cannot_lower_to_read(tmp_path, fakes):
    asked = _confirm(True)

    _text, status = _engine(tmp_path).handle_block(
        "harness: 1\ntask: cli:run\nintent: write\nparams:\n  command: /meu-eco\n"
    )

    assert status == "success"
    assert len(asked) == 1


def test_unknown_command_is_error(tmp_path, fakes):
    _confirm(True)

    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/inexistente"))

    assert status == "error"
    assert "comando não encontrado: /inexistente" in text


def test_command_without_slash_is_error_without_confirmation(tmp_path, fakes):
    asked = _confirm(True)

    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="meu-eco"))

    assert status == "error"
    assert "deve iniciar com '/'" in text
    assert asked == []


def test_unbalanced_quotes_are_error(tmp_path, fakes):
    asked = _confirm(True)

    _text, status = _engine(tmp_path).handle_block(_block("cli:run", command='/meu-eco "aberta'))

    assert status == "error"
    assert asked == []


def test_failure_carries_error_and_partial_output(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-erro"))

    assert status == "failure"
    assert 'summary: "/meu-erro falhou: deu ruim"' in text
    assert "antes de falhar" in text
    assert "exit_code: 1" in text


def test_exception_is_failure_with_partial_output(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-boom"))

    assert status == "failure"
    assert "explodiu" in text
    assert "saída parcial" in text


def test_timeout_returns_exit_124(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(
        _block("cli:run", command="/meu-lento", timeout=0.1)
    )

    assert status == "timeout"
    assert "exit_code: 124" in text
    time.sleep(0.7)  # deixa a thread abandonada terminar antes do próximo teste


def test_timeout_is_capped_by_max_timeout(tmp_path, fakes):
    text, status = _engine(tmp_path, max_timeout=0.1).handle_block(
        _block("cli:run", command="/meu-lento", timeout=60)
    )

    assert status == "timeout"
    time.sleep(0.7)


def test_personal_data_is_redacted(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-pii"))

    assert status == "success"
    assert "111.444.777-35" not in text
    assert "fulano@example.com" not in text
    assert "[redact:" in text


def test_failure_data_status_turns_success_into_failure(tmp_path, fakes):
    engine = _engine(tmp_path, failure_data_status=["incompativel"])

    text, status = engine.handle_block(_block("cli:run", command="/meu-status"))

    assert status == "failure"
    assert "status=incompativel" in text


def test_without_failure_data_status_it_stays_success(tmp_path, fakes):
    _text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-status"))

    assert status == "success"


def test_failure_stops_a_batch(tmp_path, fakes):
    text = "```crivonansky\n{}```\n```crivonansky\n{}```\n".format(
        _block("cli:run", command="/meu-status"), _block("cli:run", command="/meu-eco")
    )
    engine = _engine(tmp_path, failure_data_status=["incompativel"])

    results, error = engine.handle_text(text)

    assert error is None
    assert [item["status"] for item in results] == ["failure"]


def test_generated_file_is_an_artifact(tmp_path, fakes):
    _confirm(True)

    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-zip"))

    assert status == "success"
    assert "artifacts:" in text
    assert text.count("saida.zip") >= 2  # artefato + dados


def test_nested_result_block_is_unwrapped(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-ajuda"))

    assert status == "success"
    assert 'summary: "ajuda de 3 comando(s)"' in text
    assert "linha A" in text and "linha B" in text
    assert text.count("```") == 2  # só as cercas do result externo


def test_code_fences_in_output_do_not_break_the_result_block(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-md"))

    assert status == "success"
    assert text.count("```") == 2
    assert "'''php" in text


def test_dry_run_does_not_execute(tmp_path, fakes):
    engine = HarnessEngine(
        config=_config(tmp_path), interactive=True, dry_run=True, pack="harness_cli"
    )

    _text, status = engine.handle_block(_block("cli:run", command="/meu-eco"))

    assert status == "success"
    assert fakes["/meu-eco"].calls == []


def test_dry_run_delegates_to_tasks_that_declare_it(tmp_path):
    artifact = tmp_path / "ws" / "knowledge" / "skeleton" / "project.json"
    artifact.parent.mkdir(parents=True)
    artifact.write_text("{}", encoding="utf-8")

    engine = HarnessEngine(
        config=_config(tmp_path),
        interactive=True,
        dry_run=True,
        yes=True,
        pack="harness_clean",
    )

    text, status = engine.handle_block(_block("clean:artifacts"), yes_allowed=True)

    assert status == "success"
    assert artifact.is_file()
    assert "seriam removidas" in text


def test_help_flag_is_intercepted_by_the_executor(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:run", command="/meu-eco --help"))

    assert status == "success"
    assert fakes["/meu-eco"].calls == []
    assert "Eco de teste" in text


def test_list_shows_commands_with_classification(tmp_path, fakes):
    text, status = _engine(tmp_path).handle_block(_block("cli:list"))

    assert status == "success"
    assert "/meu-eco" in text and "(read)" in text
    assert "/meu-apagar" in text and "(destructive)" in text
    assert 'summary: "10 comando(s)"' in text


def test_list_filter_and_denied_reason(tmp_path, fakes, monkeypatch):
    from commands.complements.harness_cli.tasks import cli as module

    original = module.build_executor

    def build():
        executor = original()
        denied = _Fake("harness-exec", "Execução", _ok)
        denied.context = None
        executor.registry.register("/harness-exec", denied)
        return executor

    monkeypatch.setattr(module, "build_executor", build)
    engine = _engine(tmp_path)

    text, _ = engine.handle_block(_block("cli:list", filter="harness"))

    assert "/harness-exec" in text and "(denied)" in text
    assert "comando do harness" in text
    assert "/meu-eco" not in text
    assert 'summary: "1 comando(s)"' in text
