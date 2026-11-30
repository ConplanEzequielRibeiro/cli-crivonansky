"""``/sgg atividades``: calendário HTML com os cards do CodeTask e os commits do git log."""

from __future__ import annotations

import os

from commands.packs.sgg.lib.atividades.calendario_html import gerarCalendarioHtml
from commands.packs.sgg.lib.atividades.codetask import (
    ErroArquivoCodetask,
    consolidarArquivosCodetask,
    identificarUsuarioPrincipal,
)
from commands.packs.sgg.lib.atividades.git_log import (
    ErroArquivoGitLog,
    lerArquivoGitLog,
    vincularCommitsACards,
)

LIMITE_AVISOS_EXIBIDOS = 10


def run(pack, parsed):
    arquivosCodetask = _caminhos(parsed["codetask_files"])
    arquivoGitLog = _normalizar(parsed["git_log_csv"])
    if not arquivosCodetask and not arquivoGitLog:
        print("[red]Informe --codetask-files e/ou --git-log-csv.[/red]")
        return False, {"error": "informe --codetask-files e/ou --git-log-csv"}

    arquivosInexistentes = [
        caminho
        for caminho in arquivosCodetask + [arquivoGitLog]
        if caminho and not os.path.isfile(caminho)
    ]
    if arquivosInexistentes:
        for caminho in arquivosInexistentes:
            print(f"[red]Arquivo não encontrado: {caminho}[/red]")
        return False, {"arquivosInexistentes": arquivosInexistentes}

    avisos = []
    cards = {}
    atividades = []
    commits = []

    try:
        if arquivosCodetask:
            print(f"[yellow]Lendo {len(arquivosCodetask)} arquivo(s) do CodeTask...[/yellow]")
            consolidado = consolidarArquivosCodetask(arquivosCodetask)
            cards = consolidado["cards"]
            atividades = consolidado["atividades"]
            avisos.extend(consolidado["avisos"])

        if arquivoGitLog:
            print("[yellow]Lendo log do git...[/yellow]")
            resultadoGit = lerArquivoGitLog(arquivoGitLog)
            commits = resultadoGit["commits"]
            avisos.extend(resultadoGit["avisos"])
            vincularCommitsACards(commits, cards)
    except (ErroArquivoCodetask, ErroArquivoGitLog) as erro:
        print(f"[red]{erro}[/red]")
        return False, {"error": str(erro)}

    if not atividades and not commits:
        print("[red]Nenhuma atividade ou commit encontrado nos arquivos informados.[/red]")
        return False, {"avisos": avisos}

    usuario = (parsed["usuario"] or "").strip() or identificarUsuarioPrincipal(cards)
    pastaSaida = _normalizar(parsed["output"]) or os.getcwd()

    try:
        caminhoSaida = gerarCalendarioHtml(cards, atividades, commits, usuario, pastaSaida)
    except (IOError, OSError) as erro:
        print(f"[red]Não foi possível gravar o calendário em \"{pastaSaida}\": {erro}[/red]")
        return False, {"error": str(erro)}

    _exibirAvisos(avisos)
    commitsVinculados = len([commit for commit in commits if commit["cards"]])
    print(f"[green]Calendário gerado: {caminhoSaida}[/green]")
    print(
        f"[yellow]{len(cards)} card(s), {len(atividades)} atividade(s), "
        f"{len(commits)} commit(s)/merge(s) ({commitsVinculados} vinculados a cards).[/yellow]"
    )

    return True, {
        "file": caminhoSaida,
        "cards": len(cards),
        "atividades": len(atividades),
        "commits": len(commits),
        "commitsVinculados": commitsVinculados,
        "usuario": usuario,
        "avisos": avisos,
    }


def _normalizar(valor):
    caminho = (valor or "").strip().strip("\"'").strip()
    if not caminho:
        return ""
    return os.path.abspath(os.path.expanduser(caminho))


def _caminhos(valores):
    """Aceita lista (vírgula ou opção repetida) e também a separação por ';'."""
    caminhos = []
    for valor in valores:
        for parte in str(valor).split(";"):
            caminho = _normalizar(parte)
            if caminho:
                caminhos.append(caminho)
    return caminhos


def _exibirAvisos(avisos):
    if not avisos:
        return

    print(f"[yellow]{len(avisos)} aviso(s) durante a leitura:[/yellow]")
    for aviso in avisos[:LIMITE_AVISOS_EXIBIDOS]:
        print(f"[yellow]  - {aviso}[/yellow]")
    if len(avisos) > LIMITE_AVISOS_EXIBIDOS:
        print(f"[yellow]  ... e mais {len(avisos) - LIMITE_AVISOS_EXIBIDOS}[/yellow]")
