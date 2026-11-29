"""Despacho dos packs: ``/<pack> <sub>``."""

import sys
import types

import pytest

from core.packs.dispatch import PackCommand
from core.packs.manifest import PackManifest, SubCommand


@pytest.fixture
def calls(monkeypatch):
    """Registra os handlers em um módulo falso (import lazy)."""
    recorded: list[tuple[str, list[str]]] = []
    module = types.ModuleType("fake_pack_handlers")

    def run(pack, args):
        recorded.append((pack.name, list(args)))
        return True, {"args": list(args)}

    def fail(pack, args):
        recorded.append((pack.name, list(args)))
        return False, {"error": "falhou"}

    def silent(pack, args):
        recorded.append((pack.name, list(args)))
        return None

    module.run = run
    module.fail = fail
    module.silent = silent
    monkeypatch.setitem(sys.modules, "fake_pack_handlers", module)
    return recorded


def _manifest(**overrides):
    data = dict(
        COMMAND="docker",
        DESCRIPTION="Ambientes e containers",
        SUBS={
            "env": SubCommand("start <env>", "fake_pack_handlers:run"),
            "exec": SubCommand('--command "<cmd>"', "fake_pack_handlers:run"),
            "fail": SubCommand("fail", "fake_pack_handlers:fail"),
            "silent": SubCommand("silent", "fake_pack_handlers:silent"),
        },
    )
    data.update(overrides)
    return PackManifest(**data)


def test_dispatches_subcommand_to_the_lazy_handler(calls):
    command = PackCommand(_manifest())

    ok, data = command.execute(["env", "start", "php5"])

    assert ok is True
    assert data == {"args": ["start", "php5"]}
    assert calls == [("docker", ["start", "php5"])]


def test_handler_is_not_imported_at_registration(capsys):
    manifest = PackManifest(
        COMMAND="docker",
        DESCRIPTION="x",
        SUBS={"env": SubCommand("start", "modulo_que_nao_existe_xyz:run")},
    )
    # Construir o comando (e pedir help) não pode importar o handler.
    command = PackCommand(manifest)
    ok, _ = command.execute(["--help"])

    assert ok is True
    assert "/docker env start" in capsys.readouterr().out


def test_no_args_prints_usage_and_fails(capsys):
    command = PackCommand(_manifest())

    ok, data = command.execute([])

    assert ok is False
    assert data["error"] == "informe um subcomando"
    assert data["subcommands"] == ["env", "exec", "fail", "silent"]
    assert "Uso:" in capsys.readouterr().out


def test_unknown_subcommand_fails_with_the_usage():
    command = PackCommand(_manifest())

    ok, data = command.execute(["nope"])

    assert ok is False
    assert "subcomando desconhecido: nope" in data["error"]
    assert "env" in data["subcommands"]


def test_top_level_help_lists_subs(capsys):
    command = PackCommand(_manifest())

    ok, data = command.execute(["--help"])

    out = capsys.readouterr().out
    assert ok is True and data == {"help": True}
    assert "/docker env start <env>" in out
    assert "/docker exec --command" in out


def test_subcommand_help_does_not_run_the_handler(calls, capsys):
    command = PackCommand(_manifest())

    ok, data = command.execute(["env", "--help"])

    out = capsys.readouterr().out
    assert ok is True and data == {"help": True}
    assert "/docker env start <env>" in out
    assert calls == []


def test_handler_result_is_forwarded(calls):
    command = PackCommand(_manifest())

    ok, data = command.execute(["fail"])

    assert ok is False and data == {"error": "falhou"}


def test_handler_returning_none_is_normalized(calls):
    command = PackCommand(_manifest())

    ok, data = command.execute(["silent"])

    assert ok is True and data is None


def test_platform_mismatch_blocks_before_the_handler(calls, monkeypatch, capsys):
    monkeypatch.setattr(sys, "platform", "linux")
    command = PackCommand(_manifest(PLATFORM="win32"))

    ok, data = command.execute(["env"])

    assert ok is False
    assert "win32" in data["error"]
    assert calls == []
    assert "exige a plataforma" in capsys.readouterr().out


def test_manifest_rejects_pack_without_subcommands():
    with pytest.raises(ValueError, match="nenhum subcomando"):
        _manifest(SUBS={})


def test_subcommand_load_rejects_malformed_target():
    with pytest.raises(ValueError, match="target inválido"):
        SubCommand("x", "sem_ponto_e_sem_attr").load()
