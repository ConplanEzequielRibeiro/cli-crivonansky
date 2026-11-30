import os
import stat
import sys
import zipfile

import pytest

from commands.packs.sgg.handlers import make_zip
from tests.sgg.helpers import call

pytestmark = pytest.mark.skipif(os.name == "nt", reason="usa um 7z falso com shebang")

FAKE_7Z = """#!{python}
import os, sys, zipfile
args = sys.argv[1:]
output = args[args.index("-mx=7") + 1]
listing = [a for a in args if a.startswith("@")][0][1:]
with zipfile.ZipFile(output, "w") as archive:
    for line in open(listing, encoding="utf-8").read().splitlines():
        path = line.replace("\\\\", "/")
        if os.path.isdir(path):
            for base, _dirs, names in os.walk(path):
                for name in names:
                    archive.write(os.path.join(base, name))
        else:
            archive.write(path)
"""


@pytest.fixture
def sgg_tree(tmp_path, monkeypatch):
    root = tmp_path / "SGG"
    (root / "agenda").mkdir(parents=True)
    (root / "classes" / "AEP").mkdir(parents=True)
    (root / "agenda" / "index.php").write_text("<?php // a", encoding="utf-8")
    (root / "agenda" / "inclusoes.php").write_text("<?php // b", encoding="utf-8")
    (root / "classes" / "AEP" / "Agenda.php").write_text("<?php // c", encoding="utf-8")

    fake = tmp_path / "fake7z"
    fake.write_text(FAKE_7Z.format(python=sys.executable), encoding="utf-8")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("SEVEN_ZIP_PATH", str(fake))
    return root


def _names(path):
    with zipfile.ZipFile(path) as archive:
        return sorted(archive.namelist())


def test_zip_com_arquivos_e_pastas(sgg_tree, tmp_path):
    saida = tmp_path / "entrega.zip"
    (ok, dados), _ = call(
        "make-zip",
        [
            "--root", str(sgg_tree),
            "--files", r"agenda\index.php,agenda\inclusoes.php",
            "--folders", r"classes\AEP",
            "--output", str(saida),
        ],
    )

    assert ok is True
    assert dados["items"] == 3
    assert "agenda/index.php" in _names(saida)
    assert any(name.endswith("Agenda.php") for name in _names(saida))


def test_files_repetido_equivale_a_virgula(sgg_tree, tmp_path):
    saida = tmp_path / "dois.zip"
    (ok, dados), _ = call(
        "make-zip",
        ["--root", str(sgg_tree), "--files", r"agenda\index.php", "--files", r"agenda\inclusoes.php",
         "--output", str(saida)],
    )

    assert ok is True
    assert dados["items"] == 2


def test_pasta_absorve_arquivos_dentro_dela(sgg_tree, tmp_path):
    saida = tmp_path / "pasta.zip"
    (ok, dados), _ = call(
        "make-zip",
        ["--root", str(sgg_tree), "--files", r"agenda\index.php", "--folders", "agenda",
         "--output", str(saida)],
    )

    assert ok is True
    assert dados["items"] == 1


@pytest.mark.parametrize("valor", [r"..\fora.php", r"C:\Windows\x.php", "inexistente.php"])
def test_caminhos_invalidos_falham(sgg_tree, tmp_path, valor):
    (ok, dados), saida = call(
        "make-zip",
        ["--root", str(sgg_tree), "--files", valor, "--output", str(tmp_path / "x.zip")],
    )

    assert ok is False
    assert "error" in dados
    assert "Erro ao gerar o ZIP" in saida


def test_sem_alvos_falha(sgg_tree):
    (ok, dados), _ = call("make-zip", ["--root", str(sgg_tree)])

    assert ok is False
    assert "--files" in dados["error"]


def test_saida_existente_nao_e_sobrescrita(sgg_tree, tmp_path):
    saida = tmp_path / "ja.zip"
    saida.write_bytes(b"x")
    (ok, dados), _ = call(
        "make-zip", ["--root", str(sgg_tree), "--files", r"agenda\index.php", "--output", str(saida)]
    )

    assert ok is False
    assert "já existe" in dados["error"]


def test_raiz_padrao_vem_da_config(sgg_tree, tmp_path, monkeypatch):
    config = tmp_path / "conf.json"
    config.write_text('{"sgg": {"root": %s}}' % __import__("json").dumps(str(sgg_tree)), encoding="utf-8")
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(config))

    (ok, dados), _ = call(
        "make-zip", ["--files", r"agenda\index.php", "--output", str(tmp_path / "cfg.zip")]
    )

    assert ok is True
    assert dados["root"] == str(sgg_tree.resolve())


def test_sem_7zip_orienta_a_instalacao(sgg_tree, tmp_path, monkeypatch):
    monkeypatch.setenv("SEVEN_ZIP_PATH", str(tmp_path / "nao-existe"))
    monkeypatch.setattr(make_zip.shutil, "which", lambda _name: None)

    (ok, dados), _ = call(
        "make-zip", ["--root", str(sgg_tree), "--files", r"agenda\index.php"]
    )

    assert ok is False
    assert "7-Zip" in dados["error"]
