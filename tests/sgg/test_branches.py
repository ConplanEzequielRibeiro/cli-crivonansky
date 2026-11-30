import json
import os
import shutil
import subprocess

import pytest

from commands.packs.sgg.handlers import branches
from tests.sgg.helpers import call

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git não encontrado no PATH")

EMAIL = "dev@example.com"


def git(repo, *args):
    env = dict(
        os.environ,
        GIT_AUTHOR_NAME="Dev", GIT_AUTHOR_EMAIL=EMAIL,
        GIT_COMMITTER_NAME="Dev", GIT_COMMITTER_EMAIL=EMAIL,
    )
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q", "-b", "master")
    (path / "a.txt").write_text("a", encoding="utf-8")
    git(path, "add", ".")
    git(path, "commit", "-q", "-m", "inicio")

    for nome in ("feat-1", "feat-2"):
        git(path, "checkout", "-q", "-b", nome)
        (path / f"{nome}.txt").write_text(nome, encoding="utf-8")
        git(path, "add", ".")
        git(path, "commit", "-q", "-m", f"trabalho {nome}")
        git(path, "checkout", "-q", "master")
    git(path, "merge", "-q", "--no-ff", "-m", "Merge branch 'feat-1'", "feat-1")
    git(path, "branch", "feat-3")
    return path


@pytest.fixture
def plano(monkeypatch):
    capturado = {}

    def abrir(root, arquivo):
        capturado["arquivo"] = arquivo
        return True

    monkeypatch.setattr(branches, "_abrirTerminal", abrir)
    return capturado


def test_plano_lista_branches_mergeadas_do_autor(repo, plano):
    (ok, dados), saida = call(
        "limpar-branches", ["--autor", EMAIL, "--root", str(repo), "--apenas-local"]
    )

    assert ok is True
    assert dados["branches"] == ["feat-1"]
    conteudo = json.loads(open(plano["arquivo"], encoding="utf-8").read())
    assert conteudo["base"] == "master"
    assert conteudo["branches"][0]["mergeada"] is True
    assert "feat-1" in saida


def test_autor_sem_commits_nao_tem_o_que_limpar(repo, plano):
    (ok, dados), _ = call(
        "limpar-branches", ["--autor", "outro@example.com", "--root", str(repo), "--apenas-local"]
    )

    assert ok is True
    assert dados["branches"] == []
    assert "arquivo" not in plano


def test_pasta_que_nao_e_repositorio_falha(tmp_path, plano):
    (ok, dados), _ = call(
        "limpar-branches", ["--autor", EMAIL, "--root", str(tmp_path), "--apenas-local"]
    )

    assert ok is False
    assert "não é um repositório" in dados["erro"]


def test_sem_terminal_o_plano_fica_gravado(repo, monkeypatch):
    monkeypatch.setattr(branches, "_abrirTerminal", lambda root, arquivo: False)
    (ok, dados), _ = call(
        "limpar-branches", ["--autor", EMAIL, "--root", str(repo), "--apenas-local"]
    )

    assert ok is False
    assert os.path.isfile(dados["planoArquivo"])


@pytest.mark.parametrize(
    "assunto, esperado",
    [
        ("Merge branch 'feat-x'", ["feat-x"]),
        ("Merge branch 'feat-x' into master", ["feat-x", "master"]),
        ("Merge remote-tracking branch 'origin/feat-y'", ["feat-y"]),
        ("Merge pull request #12 from org/feat-z", ["feat-z"]),
        ("Merge tag 'v1'", []),
        ("feat-solta", ["feat-solta"]),
        ("mensagem com espaços", []),
    ],
)
def test_extrai_nomes_de_branches_dos_assuntos(assunto, esperado):
    assert branches._extrairNomes(assunto) == esperado
