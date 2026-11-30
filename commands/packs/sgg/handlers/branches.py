"""``/sgg limpar-branches``: remove branches locais e remotas a partir dos commits de um autor.

A remoção em si acontece num terminal novo (``lib/limpar_branches.ps1``), com
confirmação do usuário; este handler só analisa e grava o plano.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from commands.packs.sgg.config import sgg_root

SCRIPT_TERMINAL = Path(__file__).resolve().parent.parent / "lib" / "limpar_branches.ps1"
REMOTO = "origin"
BRANCHES_PROTEGIDAS = {"master", "main", "HEAD"}
PADRAO_MERGE = re.compile(
    r"^Merge (?:remote-tracking )?branch '([^']+)'(?: of \S+)?(?: into (\S+))?$"
)
PADRAO_PULL_REQUEST = re.compile(r"^Merge pull request #\d+ from [^/\s]+/(\S+)$")
PADRAO_ASSUNTO_SIMPLES = re.compile(r"^\S+$")


def run(pack, parsed):
    autor = (parsed["autor"] or "").strip()
    if not autor:
        return _falhar("Parâmetro --autor é obrigatório.")

    root = os.path.normpath((parsed["root"] or "").strip() or sgg_root())

    if _git(root, ["rev-parse", "--git-dir"])[0] != 0:
        return _falhar(f"'{root}' não é um repositório Git.")

    apenasLocal = bool(parsed["apenas_local"])
    desde = (parsed["desde"] or "").strip() or None
    ate = (parsed["ate"] or "").strip() or None

    if not apenasLocal:
        _atualizarRemoto(root)

    nomeBase, refBase = _resolverBranchBase(root, (parsed["branch"] or "").strip() or None)
    if not refBase:
        return _falhar("Branch de análise não encontrada (local ou em origin).")

    assuntos = _listarAssuntos(root, refBase, autor, desde, ate)
    candidatas = _extrairCandidatas(assuntos)
    locais = _listarBranches(root, "refs/heads")
    remotas = _listarBranches(root, f"refs/remotes/{REMOTO}")
    atual = _git(root, ["symbolic-ref", "--short", "-q", "HEAD"])[1].strip()

    plano = _montarPlano(root, nomeBase, refBase, atual, candidatas, locais, remotas, apenasLocal)

    print(f"[cyan]Branch de análise (protegida):[/cyan] {nomeBase}")
    print(f"[cyan]Commits analisados do autor:[/cyan] {len(assuntos)}")
    if atual:
        print(f"[cyan]Branch atual (ignorada):[/cyan] {atual}")

    if not plano:
        print("[yellow]Nenhuma branch para limpar.[/yellow]")
        return True, {"branches": [], "baseBranch": nomeBase}

    for item in plano:
        situacao = "mergeada" if item["mergeada"] else "NÃO mergeada"
        print(f"  {item['nome']} ({_descreverOnde(item)}, {situacao})")

    arquivoPlano = _gravarPlano(root, nomeBase, autor, plano)
    dados = {
        "branches": [item["nome"] for item in plano],
        "baseBranch": nomeBase,
        "planoArquivo": arquivoPlano,
    }

    if not _abrirTerminal(root, arquivoPlano):
        print("[red]Não foi possível abrir o terminal (requer Windows com PowerShell).[/red]")
        print(f"[yellow]Plano gravado em: {arquivoPlano}[/yellow]")
        return False, dados

    print(f"[green]{len(plano)} branch(es) enviada(s) para confirmação no novo terminal.[/green]")
    return True, dados


def _falhar(mensagem):
    print(f"[red]{mensagem}[/red]")
    return False, {"erro": mensagem}


def _git(root, argumentos, tempoLimite=60):
    try:
        resultado = subprocess.run(
            ["git", "-C", root] + argumentos,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=tempoLimite,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""
    return resultado.returncode, resultado.stdout


def _atualizarRemoto(root):
    codigo, _ = _git(root, ["fetch", "--prune", REMOTO], 180)
    if codigo != 0:
        print(f"[yellow]Não foi possível atualizar '{REMOTO}'; usando as referências locais.[/yellow]")


def _resolverBranchBase(root, branch):
    nomes = [branch] if branch else ["master", "main"]
    for nome in nomes:
        for ref in (f"refs/heads/{nome}", f"refs/remotes/{REMOTO}/{nome}"):
            codigo, _ = _git(root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
            if codigo == 0:
                return nome, ref
    return None, None


def _listarAssuntos(root, refBase, autor, desde, ate):
    argumentos = [
        "log",
        refBase,
        "--reverse",
        "--regexp-ignore-case",
        "--fixed-strings",
        f"--author={autor}",
        "--pretty=format:%s",
    ]
    if desde:
        argumentos.append(f"--since={desde}")
    if ate:
        argumentos.append(f"--until={ate}")
    _, saida = _git(root, argumentos, 120)
    return [linha for linha in saida.splitlines() if linha.strip()]


def _listarBranches(root, prefixo):
    _, saida = _git(root, ["for-each-ref", "--format=%(refname)", prefixo])
    nomes = set()
    for linha in saida.splitlines():
        nome = linha.strip()[len(prefixo) + 1:]
        if nome and nome != "HEAD":
            nomes.add(nome)
    return nomes


def _extrairNomes(assunto):
    assunto = assunto.strip()

    merge = PADRAO_MERGE.match(assunto)
    if merge:
        origem = merge.group(1)
        if origem.startswith(f"{REMOTO}/"):
            origem = origem[len(REMOTO) + 1:]
        return [nome for nome in (origem, merge.group(2)) if nome]

    pullRequest = PADRAO_PULL_REQUEST.match(assunto)
    if pullRequest:
        return [pullRequest.group(1)]

    if assunto.startswith("Merge "):
        return []

    if PADRAO_ASSUNTO_SIMPLES.match(assunto):
        return [assunto]

    return []


def _extrairCandidatas(assuntos):
    candidatas = {}
    for assunto in assuntos:
        for nome in _extrairNomes(assunto):
            candidatas[nome] = True
    return list(candidatas)


def _estaMergeada(root, ref, refBase):
    return _git(root, ["merge-base", "--is-ancestor", ref, refBase])[0] == 0


def _montarPlano(root, nomeBase, refBase, atual, candidatas, locais, remotas, apenasLocal):
    plano = []
    for nome in candidatas:
        if nome in BRANCHES_PROTEGIDAS or nome == nomeBase or nome == atual:
            continue

        existeLocal = nome in locais
        existeRemota = (not apenasLocal) and nome in remotas
        if not existeLocal and not existeRemota:
            continue

        refs = []
        if existeLocal:
            refs.append(f"refs/heads/{nome}")
        if existeRemota:
            refs.append(f"refs/remotes/{REMOTO}/{nome}")

        plano.append({
            "nome": nome,
            "local": existeLocal,
            "remota": existeRemota,
            "mergeada": all(_estaMergeada(root, ref, refBase) for ref in refs),
        })
    return plano


def _descreverOnde(item):
    onde = []
    if item["local"]:
        onde.append("local")
    if item["remota"]:
        onde.append(REMOTO)
    return " + ".join(onde)


def _gravarPlano(root, nomeBase, autor, plano):
    descritor, caminho = tempfile.mkstemp(prefix="limpar-branches-", suffix=".json")
    conteudo = {"root": root, "base": nomeBase, "autor": autor, "branches": plano}
    with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
        json.dump(conteudo, arquivo)
    return caminho


def _abrirTerminal(root, arquivoPlano):
    if os.name != "nt":
        return False

    executavel = shutil.which("powershell") or shutil.which("pwsh")
    if not executavel:
        return False

    comando = [
        executavel,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT_TERMINAL),
        "-Root",
        root,
        "-Plano",
        arquivoPlano,
    ]
    try:
        subprocess.Popen(comando, creationflags=subprocess.CREATE_NEW_CONSOLE)
    except OSError:
        return False
    return True
