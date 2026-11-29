"""Packs /docker e /db registrados."""

import json

import pytest

from core.bootstrap import build_executor


@pytest.fixture(scope="module")
def executor():
    return build_executor()


def _run(executor, line):
    output = executor.execute(line)
    ok, data = executor.last_result
    return ok, data, output


def test_packs_are_registered(executor):
    commands = executor.registry.all()

    for name in ("/docker", "/db"):
        assert name in commands, name
        assert commands[name].owns_help is True

    for old in ("/environment", "/docker-container-run", "/container-terminal", "/db-tools"):
        assert old not in commands, old


def test_docker_help_lists_every_subcommand(executor):
    ok, data, output = _run(executor, "/docker --help")

    assert ok is True and data == {"help": True}
    for expected in (
        "/docker env list",
        "/docker exec --container",
        "/docker shell <container>",
        "/docker logs <container>",
    ):
        assert expected in output, expected


def test_docker_env_list_reads_the_config(executor, tmp_path, monkeypatch):
    config = tmp_path / "crivonansky.json"
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(config))
    config.write_text(
        json.dumps({"docker": {"environments": {"dev": "C:/nao-existe.yml"}}}),
        encoding="utf-8",
    )

    ok, data, output = _run(executor, "/docker env list")

    assert ok is True
    assert data == {"environments": {"dev": "MISSING"}}
    assert "Ambientes disponíveis" in output


def test_docker_env_empty_suggests_init(tmp_path, monkeypatch):
    config = tmp_path / "crivonansky.json"
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(config))
    executor = build_executor()

    ok, data, output = _run(executor, "/docker env list")

    assert ok is True
    assert data == {"environments": {}}
    assert "/docker env init" in output


def test_docker_exec_requires_container_and_command(executor):
    ok, data, _ = _run(executor, "/docker exec")

    assert ok is False
    assert data["error"] == "informe o container"

    ok, data, _ = _run(executor, "/docker exec --container php-5")

    assert ok is False
    assert data["error"] == "informe o comando"


def test_docker_shell_requires_a_container(executor):
    ok, data, _ = _run(executor, "/docker shell")

    assert ok is False
    assert data["error"] == "informe o nome do container"


def test_docker_logs_requires_a_container(executor):
    ok, data, _ = _run(executor, "/docker logs")

    assert ok is False
    assert data["error"] == "informe o container"


def test_db_tools_requires_an_action(executor):
    ok, data, _ = _run(executor, "/db tools")

    assert ok is False
    assert data["error"] == "nenhuma ação especificada"


def test_db_tools_reports_missing_dump(executor, tmp_path):
    missing = tmp_path / "nao-existe.sql"

    ok, data, _ = _run(executor, f'/db tools --optimize "{missing}"')

    assert ok is False
    assert "arquivo não encontrado" in data["error"]
