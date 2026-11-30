import json

import pytest

from commands.packs.sgg.handlers import homolog
from tests.sgg.helpers import call


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    www = tmp_path / "www"
    base = www / "SGG"
    (base / "include").mkdir(parents=True)
    (base / ".git").mkdir()
    (base / "include" / "confere_ips_paineis_admin.php").write_bytes(
        "<?php function confere_ips_paineis_admin(){ return 'x'; }".encode("latin-1")
    )
    (base / "include" / "login_usuario.php").write_bytes(
        (
            "<?php\n"
            "$result = login();\n"
            'if (!$result["success"] || !$result){\n'
            "    echo 'bloqueado ç';\n"
            "}\n"
            "echo 'ok';\n"
        ).encode("latin-1")
    )

    config = tmp_path / "conf.json"
    config.write_text(
        json.dumps({"sgg": {"root": str(base), "www_root": str(www)}}), encoding="utf-8"
    )
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(config))
    monkeypatch.setattr(homolog, "_copy_to_clipboard", lambda text: None)
    monkeypatch.setattr(homolog, "_open_in_browser", lambda url: None)
    monkeypatch.setattr(homolog, "_host_ip", lambda: "10.0.0.5")
    return www


def test_create_copia_sem_git_e_aplica_os_patches(ambiente):
    (ok, dados), _ = call("homolog", ["create", "--env", "hom1"])

    destino = ambiente / "hom1"
    assert ok is True
    assert dados["url"] == "http://10.0.0.5/hom1/admin/"
    assert not (destino / ".git").exists()
    assert "return;" in (destino / "include" / "confere_ips_paineis_admin.php").read_text(
        encoding="utf-8"
    )
    login = (destino / "include" / "login_usuario.php").read_bytes().decode("latin-1")
    assert "bloqueado" not in login
    assert "echo 'ok';" in login


def test_create_duas_vezes_falha(ambiente):
    call("homolog", ["create", "--env", "hom1"])
    (ok, dados), _ = call("homolog", ["create", "--env", "hom1"])

    assert ok is False
    assert dados["error"] == "ambiente já existe"


def test_destroy_remove_o_ambiente(ambiente):
    call("homolog", ["create", "--env", "hom1"])
    (ok, _), _ = call("homolog", ["destroy", "--env", "hom1"])

    assert ok is True
    assert not (ambiente / "hom1").exists()
    assert (ambiente / "SGG").exists()


def test_destroy_inexistente_falha(ambiente):
    (ok, dados), _ = call("homolog", ["destroy", "--env", "nada"])

    assert ok is False
    assert dados["error"] == "ambiente não encontrado"


@pytest.mark.parametrize("nome", ["..", "a/b", "a\\b", "../SGG"])
def test_nome_com_caminho_e_recusado(ambiente, nome):
    (ok, dados), _ = call("homolog", ["destroy", "--env", nome])

    assert ok is False
    assert "inválido" in dados["error"]
    assert (ambiente / "SGG").exists()
