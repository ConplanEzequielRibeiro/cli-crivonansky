"""Configuração única dos packs: base + overlay local."""

import json
from pathlib import Path

from core.packs import config as conf


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_without_file_returns_version_only(tmp_path):
    assert conf.load_config(str(tmp_path / "nao-existe.json")) == {"version": 1}


def test_overlay_is_merged_over_the_base(tmp_path):
    base = write(
        tmp_path / "crivonansky.json",
        {"version": 1, "docker": {"environments": {"a": "x"}}, "llm": {"port": 8080}},
    )
    write(
        tmp_path / "crivonansky.local.json",
        {"docker": {"environments": {"b": "y"}}, "llm": {"port": 9090, "host": "h"}},
    )

    data = conf.load_config(str(base))

    assert data["docker"]["environments"] == {"a": "x", "b": "y"}
    assert data["llm"] == {"port": 9090, "host": "h"}


def test_malformed_file_is_ignored(tmp_path):
    base = tmp_path / "crivonansky.json"
    base.write_text("{nao e json", encoding="utf-8")

    assert conf.load_config(str(base)) == {"version": 1}


def test_non_mapping_file_is_ignored(tmp_path):
    base = write(tmp_path / "crivonansky.json", [1, 2, 3])

    assert conf.load_config(str(base)) == {"version": 1}


def test_env_var_sets_the_default_path(tmp_path, monkeypatch):
    base = write(tmp_path / "custom.json", {"version": 1, "desktop": {"apps": {"x": 1}}})
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(base))

    assert conf.config_path() == base
    assert conf.desktop_apps() == {"x": 1}


def test_explicit_path_wins_over_env(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(tmp_path / "enV.json"))
    explicit = tmp_path / "explicito.json"

    assert conf.config_path(str(explicit)) == explicit


def test_local_path_keeps_the_stem(tmp_path):
    assert conf.local_path(tmp_path / "crivonansky.json").name == (
        "crivonansky.local.json"
    )


def test_docker_environments_reads_the_section(tmp_path):
    base = write(
        tmp_path / "crivonansky.json",
        {"docker": {"environments": {"dev": "C:/dev.yml"}}},
    )

    assert conf.docker_environments(path=str(base)) == {"dev": "C:/dev.yml"}


def test_docker_environments_accepts_object_values(tmp_path):
    base = write(
        tmp_path / "crivonansky.json",
        {
            "docker": {
                "environments": {
                    "a": {"compose": "C:/a.yml"},
                    "b": {"path": "C:/b.yml"},
                    "c": 1,
                }
            }
        },
    )

    assert conf.docker_environments(path=str(base)) == {
        "a": "C:/a.yml",
        "b": "C:/b.yml",
    }


def test_desktop_sections(tmp_path):
    base = write(
        tmp_path / "crivonansky.json",
        {
            "desktop": {
                "workspaces": {"dev": {"apps": []}},
                "metrics_file": "C:/metricas.json",
                "apps": {"editor": "C:/editor.exe"},
            }
        },
    )

    assert conf.desktop_workspaces(path=str(base)) == {"dev": {"apps": []}}
    assert conf.desktop_metrics_file(path=str(base)) == "C:/metricas.json"
    assert conf.desktop_apps(path=str(base)) == {"editor": "C:/editor.exe"}


def test_desktop_without_config_returns_empty(tmp_path):
    base = write(tmp_path / "crivonansky.json", {"version": 1})

    assert conf.desktop_workspaces(path=str(base)) == {}
    assert conf.desktop_metrics_file(path=str(base)) is None
    assert conf.desktop_apps(path=str(base)) == {}


def test_repo_config_is_structure_only():
    """O `crivonansky.json` versionado não pode ter paths da máquina."""
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "crivonansky.json").read_text(encoding="utf-8"))

    assert data["version"] == 1
    # Ambientes versionados precisam ser relativos ao repositório (sem path de máquina).
    for value in data["docker"]["environments"].values():
        assert not Path(value).is_absolute()
        assert (root / value).is_file(), value
    assert data["desktop"]["workspaces"] == {}
    text = (root / "crivonansky.json").read_text(encoding="utf-8")
    assert "C:/" not in text and "C:\\\\" not in text


def test_set_docker_environments_writes_the_local_overlay(tmp_path):
    base = write(
        tmp_path / "crivonansky.json",
        {"version": 1, "docker": {"environments": {}}},
    )

    target, written = conf.set_docker_environments(
        {"dev": "C:/dev.yml"}, path=str(base)
    )

    assert written is True
    assert target == tmp_path / "crivonansky.local.json"
    assert json.loads(target.read_text(encoding="utf-8")) == {
        "docker": {"environments": {"dev": "C:/dev.yml"}}
    }
    # o arquivo versionado permanece intacto
    assert json.loads(base.read_text(encoding="utf-8"))["docker"]["environments"] == {}
    # e a leitura mescla o overlay
    assert conf.docker_environments(path=str(base)) == {"dev": "C:/dev.yml"}


def test_set_docker_environments_respects_force(tmp_path):
    base = write(tmp_path / "crivonansky.json", {"version": 1})
    conf.set_docker_environments({"dev": "C:/dev.yml"}, path=str(base))

    target, written = conf.set_docker_environments(
        {"outro": "C:/outro.yml"}, path=str(base)
    )

    assert written is False
    assert json.loads(target.read_text(encoding="utf-8"))["docker"]["environments"] == {
        "dev": "C:/dev.yml"
    }
