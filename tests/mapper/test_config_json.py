"""Configuração única: seção ``mapper`` do crivonansky.json (F5a)."""

import json

import pytest
import yaml

from commands.complements.mapper_core import config


def _write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def _use_base(tmp_path, monkeypatch, data):
    base = tmp_path / "crivonansky.json"
    _write(base, data)
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(base))
    monkeypatch.delenv("MAPPER_CONFIG", raising=False)
    monkeypatch.delenv("HARNESS_CONFIG", raising=False)
    return base


def test_load_config_reads_the_mapper_section(tmp_path, monkeypatch):
    base = _use_base(
        tmp_path,
        monkeypatch,
        {"mapper": {"workspace": "ws", "legacy": {"repo_path": "repo"}}},
    )

    data = config.load_config()

    assert data["workspace"] == "ws"
    assert data["legacy"]["repo_path"] == "repo"
    assert data["_path"] == str(base.resolve())


def test_load_config_reads_legacy_harness_section(tmp_path, monkeypatch):
    _use_base(
        tmp_path,
        monkeypatch,
        {"harness": {"workspace": "ws", "legacy": {"repo_path": "repo"}}},
    )

    data = config.load_config()

    assert data["workspace"] == "ws"
    assert data["legacy"]["repo_path"] == "repo"


def test_local_overlay_wins(tmp_path, monkeypatch):
    base = _use_base(
        tmp_path,
        monkeypatch,
        {"mapper": {"workspace": "ws", "output": {"ask_budget": 100}}},
    )
    (tmp_path / "crivonansky.local.json").write_text(
        json.dumps({"mapper": {"output": {"ask_budget": 900}}}), encoding="utf-8"
    )

    assert config.load_config()["output"]["ask_budget"] == 900


def test_json_file_with_section_or_standalone(tmp_path):
    with_section = tmp_path / "custom.json"
    _write(with_section, {"mapper": {"workspace": "a"}})
    assert config.load_config(str(with_section))["workspace"] == "a"

    standalone = tmp_path / "standalone.json"
    _write(standalone, {"workspace": "b"})
    assert config.load_config(str(standalone))["workspace"] == "b"


def test_legacy_yaml_still_loads(tmp_path, monkeypatch):
    path = tmp_path / "mapper.yaml"
    path.write_text(yaml.safe_dump({"workspace": "ws"}), encoding="utf-8")
    monkeypatch.setenv("MAPPER_CONFIG", str(path))

    assert config.load_config()["workspace"] == "ws"


def test_relative_paths_resolve_against_the_config_file(tmp_path, monkeypatch):
    _use_base(tmp_path, monkeypatch, {"mapper": {"workspace": "data/ws"}})

    data = config.load_config()

    assert config.get_workspace(data) == str((tmp_path / "data" / "ws").resolve())


def test_missing_config_has_a_clear_error(tmp_path, monkeypatch):
    base = tmp_path / "crivonansky.json"
    _write(base, {"version": 1})
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(base))
    monkeypatch.delenv("MAPPER_CONFIG", raising=False)
    monkeypatch.delenv("HARNESS_CONFIG", raising=False)
    monkeypatch.setattr(config, "LEGACY_CONFIG", str(tmp_path / "nao-existe.yaml"))
    monkeypatch.setattr(config, "LEGACY_HARNESS_CONFIG", str(tmp_path / "nao-existe2.yaml"))

    with pytest.raises(config.ConfigError, match="seção 'mapper'"):
        config.load_config()


def test_explicit_root_path_still_applies_the_local_overlay(tmp_path, monkeypatch):
    """``/mapper prepare`` passa o caminho da config raiz; a seção ``mapper``
    pode existir só no ``crivonansky.local.json``."""
    base = _use_base(tmp_path, monkeypatch, {"docker": {}})
    (tmp_path / "crivonansky.local.json").write_text(
        json.dumps({"mapper": {"workspace": "ws"}}), encoding="utf-8"
    )

    data = config.load_config(str(base))

    assert data["workspace"] == "ws"
