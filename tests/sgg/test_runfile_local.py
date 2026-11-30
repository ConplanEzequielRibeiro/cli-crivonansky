"""runfile.local.py: tasks da empresa na sintaxe nova (/docker env, /desktop apps)."""

import shutil
from pathlib import Path

import pytest

from core.run import api
from core.run.api import get_registry
from core.run.loader import load_runfile

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def registry(tmp_path, monkeypatch):
    shutil.copy(ROOT / "runfile.py", tmp_path / "runfile.py")
    shutil.copy(ROOT / "runfile.local.py", tmp_path / "runfile.local.py")
    monkeypatch.chdir(tmp_path)
    assert load_runfile(None) is True
    return get_registry()


def _local_globals(registry):
    return registry.get("day_start").fn.__globals__


def test_tasks_da_empresa_estao_registradas(registry):
    nomes = set(registry.all())

    assert {"day_start", "day_end", "daily_cleanup", "weekly_cleanup", "week_end",
            "system_maintenance", "sgg_lint"} <= nomes
    # as tasks padrao do runfile versionado continuam disponiveis
    assert {"sync_clock", "update_apps", "clean_temp", "maintenance"} <= nomes


def test_default_local_substitui_o_padrao(registry):
    assert registry.get("default").description.startswith("Task padrao: inicia")


def test_day_start_usa_a_sintaxe_nova(registry, monkeypatch):
    linhas = []
    escopo = _local_globals(registry)
    monkeypatch.setitem(escopo, "cmd", lambda linha: linhas.append(linha) or {"success": True})

    registry.get("day_start").fn()

    assert linhas == ["/docker env start --env php5", "/desktop apps --workspace sgg"]


def test_day_start_interrompe_quando_um_comando_falha(registry, monkeypatch):
    linhas = []
    escopo = _local_globals(registry)
    monkeypatch.setitem(escopo, "cmd", lambda linha: linhas.append(linha) or {"success": False})

    with pytest.raises(RuntimeError, match="comando falhou"):
        registry.get("day_start").fn()

    assert linhas == ["/docker env start --env php5"]


def test_day_end_para_o_ambiente_e_limpa(registry, monkeypatch):
    linhas, chamadas = [], []
    escopo = _local_globals(registry)
    monkeypatch.setitem(escopo, "cmd", lambda linha: linhas.append(linha) or {"success": True})
    monkeypatch.setitem(escopo, "_ensure_containers_stopped", lambda timeout=0: chamadas.append(timeout))
    for nome in ("_clear", "_remove_patterns"):
        monkeypatch.setitem(escopo, nome, lambda *a, **k: None)

    registry.get("day_end").fn()

    assert linhas == ["/docker env stop --env php5"]
    assert chamadas == [escopo["STOP_TIMEOUT_S"]]


def test_sgg_lint_exige_o_caminho_do_container(registry):
    with pytest.raises(RuntimeError, match="SGG_ROOT_CONTAINER"):
        registry.get("sgg_lint").fn()


def test_espera_os_containers_pararem(registry, monkeypatch):
    escopo = _local_globals(registry)
    estados = iter([["php-5", "db-8"], ["db-8"], []])
    monkeypatch.setitem(escopo, "_running_containers", lambda: next(estados))
    monkeypatch.setitem(escopo, "STOP_POLL_S", 0)
    monkeypatch.setattr(escopo["shutil"], "which", lambda _n: "docker")

    escopo["_ensure_containers_stopped"](30)


def test_containers_ativos_apos_o_prazo_falha(registry, monkeypatch):
    escopo = _local_globals(registry)
    monkeypatch.setitem(escopo, "_running_containers", lambda: ["php-5"])
    monkeypatch.setitem(escopo, "STOP_POLL_S", 0)
    monkeypatch.setattr(escopo["shutil"], "which", lambda _n: "docker")

    with pytest.raises(RuntimeError, match="Containers ainda ativos: php-5"):
        escopo["_ensure_containers_stopped"](0)
