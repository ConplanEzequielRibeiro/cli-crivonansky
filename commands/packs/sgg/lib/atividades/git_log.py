import codecs
import re
from datetime import datetime


PADRAO_MERGE = re.compile(
    r"^Merge (?:remote-tracking )?branch '(?P<origem>[^']+)'(?: into (?P<destino>\S+))?",
    re.IGNORECASE,
)
PADRAO_NUMERO_TICKET = re.compile(r"\d{5,}")
FORMATOS_DATA = ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M")


class ErroArquivoGitLog(Exception):
    pass


def detectarEncoding(conteudo):
    if conteudo.startswith(codecs.BOM_UTF16_LE) or conteudo.startswith(codecs.BOM_UTF16_BE):
        return "utf-16"
    if conteudo.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    if len(conteudo) > 1 and conteudo[1:2] == b"\x00":
        return "utf-16-le"
    try:
        conteudo.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


def converterData(valor):
    for formato in FORMATOS_DATA:
        try:
            return datetime.strptime(valor.strip(), formato)
        except ValueError:
            continue
    return None


def removerPrefixoRemoto(branch):
    if branch.startswith("origin/"):
        return branch[len("origin/"):]
    return branch


def classificarMensagem(mensagem):
    if mensagem.startswith("Revert "):
        return {"tipo": "revert", "branches": []}

    resultadoMerge = PADRAO_MERGE.match(mensagem)
    if resultadoMerge:
        branches = [removerPrefixoRemoto(resultadoMerge.group("origem"))]
        if resultadoMerge.group("destino"):
            branches.append(resultadoMerge.group("destino"))
        return {"tipo": "merge", "branches": branches}

    if " " not in mensagem.strip():
        return {"tipo": "commit", "branches": [mensagem.strip()]}

    return {"tipo": "commit", "branches": []}


def lerArquivoGitLog(caminhoCsv):
    try:
        with open(caminhoCsv, "rb") as arquivo:
            conteudo = arquivo.read()
    except (IOError, OSError) as erro:
        raise ErroArquivoGitLog("Não foi possível abrir \"{0}\": {1}".format(caminhoCsv, erro))

    texto = conteudo.decode(detectarEncoding(conteudo), errors="replace").lstrip("﻿")
    commits = []
    avisos = []

    for numeroLinha, linha in enumerate(texto.splitlines(), start=1):
        if not linha.strip():
            continue

        partes = [parte.strip() for parte in linha.split("|", 2)]
        if len(partes) < 3:
            avisos.append("Linha {0} ignorada (formato inválido): {1}".format(numeroLinha, linha.strip()[:80]))
            continue

        dataCommit = converterData(partes[0])
        if dataCommit is None:
            avisos.append("Linha {0} ignorada (data inválida): {1}".format(numeroLinha, partes[0]))
            continue

        classificacao = classificarMensagem(partes[2])
        commits.append({
            "dia": dataCommit.strftime("%Y-%m-%d"),
            "hora": dataCommit.strftime("%H:%M"),
            "hash": partes[1],
            "mensagem": partes[2],
            "tipo": classificacao["tipo"],
            "branches": classificacao["branches"],
            "cards": [],
        })

    commits.sort(key=lambda commit: (commit["dia"], commit["hora"]))
    return {"commits": commits, "avisos": avisos}


def vincularCommitsACards(commits, cards):
    cardsPorBranch = {}
    cardsPorTicket = {}
    for card in cards.values():
        if card.get("branch"):
            cardsPorBranch.setdefault(card["branch"].lower(), set()).add(card["id"])
        for ticket in card.get("tickets") or []:
            if ticket.get("numero"):
                cardsPorTicket.setdefault(str(ticket["numero"]), set()).add(card["id"])

    for commit in commits:
        idsCards = set()
        for branch in commit["branches"]:
            idsCards.update(cardsPorBranch.get(branch.lower(), set()))
            for numero in PADRAO_NUMERO_TICKET.findall(branch):
                idsCards.update(cardsPorTicket.get(numero, set()))
        commit["cards"] = sorted(idsCards)
