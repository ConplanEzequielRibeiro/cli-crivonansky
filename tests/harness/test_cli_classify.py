"""Classificação dos comandos da CLI para o cli:run (T03)."""

from commands.complements.harness_cli.classify import (
    classify,
    cli_settings,
    describe,
)


def _cfg(commands=None, **cli):
    node = dict(cli)
    if commands is not None:
        node["commands"] = commands
    return {"cli": node}


def test_fixed_block_ignores_harness_yaml():
    config = _cfg({"/harness": "read", "/harness-exec": "read", "/container-terminal": "write"})

    for name in ("/harness", "/harness-exec", "/harness-cli", "/harness-novo", "/container-terminal"):
        result = classify(name, [], config)
        assert result.intent == "denied", name
        assert result.source == "bloqueio fixo"


def test_fixed_block_survives_case_and_slash_variations():
    for name in ("/HARNESS-EXEC", "//harness", "  /Harness  ", "/Container-Terminal"):
        assert classify(name, [], {}).intent == "denied", name


def test_harness_yaml_overrides_builtin():
    assert classify("/help", [], {}).intent == "read"
    assert classify("/help", [], _cfg({"/help": "write"})).intent == "write"
    assert classify("/metrics-report", [], _cfg({"/help": "write"})).intent == "read"


def test_yaml_key_without_slash_and_case_is_accepted():
    config = _cfg({"Meu-Comando": "read"})

    assert classify("/meu-comando", [], config).intent == "read"


def test_unknown_command_is_write_never_read():
    assert classify("/meu-comando", [], {}).intent == "write"
    assert classify("/meu-comando", [], _cfg(default_intent="read")).intent == "write"
    assert classify("/meu-comando", [], _cfg(default_intent="lixo")).intent == "write"
    assert classify("/meu-comando", [], _cfg(default_intent="destructive")).intent == "destructive"
    assert classify("/meu-comando", [], _cfg(default_intent="denied")).intent == "denied"


def test_environment_read_only_for_list():
    assert classify("/environment", ["list"], {}).intent == "read"
    assert classify("/environment", ["list", "--running"], {}).intent == "read"
    assert classify("/environment", ["start", "dev"], {}).intent == "write"
    assert classify("/environment", [], {}).intent == "write"


def test_db_tools_install_is_destructive_optimize_is_write():
    install = classify("/db-tools", ["--install", "dump.sql"], {})

    assert install.intent == "destructive"
    assert install.reason
    assert classify("/db-tools", ["--optimize", "dump.sql"], {}).intent == "write"
    assert classify("/db-tools", ["--optimize", "x.sql", "--install"], {}).intent == "destructive"


def test_run_watch_is_denied_tasks_flag_is_read():
    assert classify("/run", ["watch", "default"], {}).intent == "denied"
    assert classify("/run", ["--tasks"], {}).intent == "read"
    assert classify("/run", ["list"], {}).intent == "read"
    assert classify("/run", ["run", "build"], {}).intent == "write"


def test_interactive_builtins_are_denied_but_releasable():
    for name in ("/site-capture", "/load-app", "/task", "/send-capoeira-host"):
        denied = classify(name, [], {})
        assert denied.intent == "denied", name
        assert "cli.commands" in denied.reason
        assert classify(name, [], _cfg({name: "write"})).intent == "write", name


def test_rule_precedence_denied_then_destructive_then_read():
    spec = {
        "default": "write",
        "read_when": ["--x"],
        "destructive_when": ["--x", "--y"],
        "denied_when": ["--y"],
    }
    config = _cfg({"/meu": spec})

    assert classify("/meu", ["--x"], config).intent == "destructive"
    assert classify("/meu", ["--x", "--y"], config).intent == "denied"
    assert classify("/meu", ["--z"], config).intent == "write"


def test_flag_with_value_matches_and_subcommand_only_in_first_position():
    config = _cfg({"/meu": {"default": "write", "read_when": ["list", "--tasks"]}})

    assert classify("/meu", ["--tasks=3"], config).intent == "read"
    assert classify("/meu", ["list"], config).intent == "read"
    assert classify("/meu", ["LIST"], config).intent == "read"
    assert classify("/meu", ["start", "list"], config).intent == "write"


def test_string_rule_value_is_accepted():
    config = _cfg({"/meu": {"default": "write", "destructive_when": "--apagar"}})

    assert classify("/meu", ["--apagar"], config).intent == "destructive"


def test_invalid_classification_is_write_with_reason():
    config = _cfg({"/meu": "perigoso", "/outro": 42})

    for name in ("/meu", "/outro"):
        result = classify(name, [], config)
        assert result.intent == "write"
        assert "inválida" in result.reason


def test_mapping_without_default_is_write():
    config = _cfg({"/meu": {"read_when": ["list"]}})

    assert classify("/meu", [], config).intent == "write"
    assert classify("/meu", ["list"], config).intent == "read"


def test_describe_summarizes_rules():
    label, note = describe("/db-tools", {})
    assert label == "write; destructive: --install"

    label, note = describe("/run", {})
    assert label == "write; denied: watch; read: --tasks, list"
    assert "watch" in note

    label, note = describe("/harness-exec", {})
    assert label == "denied"
    assert "harness" in note

    label, note = describe("/meu-comando", {})
    assert label == "write"
    assert "sem classificação" in note


def test_settings_defaults_and_clamp():
    defaults = cli_settings({})

    assert defaults == {
        "timeout": 120.0,
        "max_timeout": 600.0,
        "default_intent": "write",
        "failure_data_status": [],
        "local_commands": 0,
    }
    clamped = cli_settings(_cfg({"/a": "read"}, timeout=900, max_timeout=300))
    assert clamped["timeout"] == 300.0
    assert clamped["local_commands"] == 1
    assert cli_settings(_cfg(timeout="abc"))["timeout"] == 120.0
    assert cli_settings(_cfg(timeout=-5))["timeout"] == 120.0
    assert cli_settings(_cfg(failure_data_status="incompativel"))["failure_data_status"] == [
        "incompativel"
    ]
    assert cli_settings({"cli": "lixo"})["timeout"] == 120.0
