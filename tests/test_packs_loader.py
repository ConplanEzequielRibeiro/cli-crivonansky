"""Descoberta e registro dos packs (``commands/packs/<nome>/pack.py``)."""

import textwrap

import pytest

from core.packs.registry import discover, load_packs, package_root
from core.registry import CommandRegistry


def make_package(tmp_path, monkeypatch, name, packs):
    """Cria uma package temporária com um ``pack.py`` por pasta e a importa."""
    root = tmp_path / name
    root.mkdir(parents=True, exist_ok=True)
    (root / "__init__.py").write_text("", encoding="utf-8")
    for folder, source in packs.items():
        pack_dir = root / folder
        pack_dir.mkdir(parents=True)
        (pack_dir / "__init__.py").write_text("", encoding="utf-8")
        (pack_dir / "handlers.py").write_text(
            "def run(pack, parsed):\n    return True, {'args': dict(parsed)}\n",
            encoding="utf-8",
        )
        (pack_dir / "pack.py").write_text(textwrap.dedent(source), encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    return name


PACK_OK = """
from core.packs.args import Option
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="demo",
    DESCRIPTION="Pack de teste",
    SUBS={"run": SubCommand("", "%s.demo.handlers:run", options=(Option("x"),))},
)
"""


def test_discover_reads_pack_manifests(tmp_path, monkeypatch):
    package = make_package(
        tmp_path, monkeypatch, "packs_ok", {"demo": PACK_OK % "packs_ok"}
    )

    found = discover(package)

    assert [folder for folder, _ in found] == ["demo"]
    assert found[0][1].COMMAND == "demo"


def test_load_packs_registers_the_command(tmp_path, monkeypatch):
    package = make_package(
        tmp_path, monkeypatch, "packs_load", {"demo": PACK_OK % "packs_load"}
    )
    registry = CommandRegistry()

    registered = load_packs(registry, context=None, package=package)

    assert registered == ["demo"]
    command = registry.get("/demo")
    assert command is not None

    ok, data = command.execute(["run", "--x", "valor"])
    assert ok is True and data == {"args": {"x": "valor"}}


def test_folders_without_pack_py_are_ignored(tmp_path, monkeypatch):
    package = make_package(
        tmp_path, monkeypatch, "packs_ignored", {"demo": PACK_OK % "packs_ignored"}
    )
    (tmp_path / "packs_ignored" / "vazio").mkdir()

    found = discover(package)

    assert [folder for folder, _ in found] == ["demo"]


def test_duplicate_command_between_packs_fails(tmp_path, monkeypatch):
    package = make_package(
        tmp_path,
        monkeypatch,
        "packs_dup",
        {
            "a": PACK_OK % "packs_dup",
            "b": PACK_OK % "packs_dup",
        },
    )

    with pytest.raises(ValueError, match="comando duplicado"):
        load_packs(CommandRegistry(), package=package)


def test_pack_without_manifest_fails(tmp_path, monkeypatch):
    package = make_package(
        tmp_path,
        monkeypatch,
        "packs_sem_manifesto",
        {"demo": "PACK = {}\n"},
    )

    with pytest.raises(ValueError, match="deve expor um PackManifest"):
        discover(package)


def test_real_package_is_discoverable():
    assert package_root() is not None
    assert len(discover()) >= 6


def test_executor_registers_packs_without_duplicates():
    from core.bootstrap import build_executor

    executor = build_executor()
    names = list(executor.registry.all())

    assert "/help" in names
    assert len(names) == len(set(names))


def test_missing_package_returns_empty():
    registry = CommandRegistry()

    assert load_packs(registry, package="package_que_nao_existe_xyz") == []
    assert registry.all() == {}
