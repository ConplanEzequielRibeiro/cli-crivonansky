import html
import json
import re
import zipfile
from datetime import datetime


PADRAO_BARRAS_ANTES_DE_ASPAS = re.compile(r"\\+([\"'`])")
PADRAO_NEGRITO_HTML = re.compile(r"</?b>", re.IGNORECASE)
PADRAO_TAG_HTML = re.compile(r"</?[a-zA-Z][^>]*>")
PADRAO_ORIGEM_URL = re.compile(r"^(https?://[^/]+)")


class ErroArquivoCodetask(Exception):
    pass


def limparTexto(texto):
    if not texto:
        return ""

    textoLimpo = texto.replace("[QUEBRA_LINHA]", "\n")
    textoLimpo = PADRAO_BARRAS_ANTES_DE_ASPAS.sub(r"\1", textoLimpo)
    textoLimpo = textoLimpo.replace("\\/", "/")
    textoLimpo = PADRAO_NEGRITO_HTML.sub("**", textoLimpo)
    textoLimpo = PADRAO_TAG_HTML.sub("", textoLimpo)
    textoLimpo = html.unescape(textoLimpo)
    return "\n".join(linha.rstrip() for linha in textoLimpo.split("\n")).strip()


def converterDataBrasileira(valor):
    if not valor:
        return None

    for formato in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor.strip(), formato)
        except ValueError:
            continue
    return None


def converterDataIso(valor):
    if not valor:
        return None

    for formato in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(valor.strip()[:19], formato)
        except ValueError:
            continue
    return None


def extrairNome(valor):
    if isinstance(valor, dict):
        return valor.get("nome")
    return valor


def montarCard(dadosCard):
    urlCard = dadosCard.get("url") or ""
    origem = PADRAO_ORIGEM_URL.match(urlCard)
    criadoEm = converterDataIso(dadosCard.get("criadoEm"))

    return {
        "id": dadosCard.get("id"),
        "titulo": limparTexto(dadosCard.get("titulo")),
        "url": urlCard,
        "origem": origem.group(1) if origem else "",
        "lista": extrairNome(dadosCard.get("lista")),
        "tipo": extrairNome(dadosCard.get("tipo")),
        "prioridade": extrairNome(dadosCard.get("prioridade")),
        "cliente": dadosCard.get("cliente"),
        "branch": dadosCard.get("branch"),
        "criadoEm": criadoEm.strftime("%Y-%m-%d %H:%M") if criadoEm else None,
        "arquivado": bool(dadosCard.get("arquivado")),
        "tickets": [
            {"numero": ticket.get("numero"), "url": ticket.get("url")}
            for ticket in dadosCard.get("tickets") or []
        ],
        "desenvolvedores": [
            {"login": pessoa.get("login"), "nome": pessoa.get("nome"), "horas": pessoa.get("horas")}
            for pessoa in dadosCard.get("desenvolvedores") or []
        ],
        "testadores": [
            {"login": pessoa.get("login"), "nome": pessoa.get("nome"), "horas": pessoa.get("horas")}
            for pessoa in dadosCard.get("testadores") or []
        ],
    }


def montarAtividade(dadosAtividade, idCard):
    dataAtividade = converterDataBrasileira(dadosAtividade.get("dataCompleta") or dadosAtividade.get("data"))
    if dataAtividade is None:
        return None

    return {
        "id": dadosAtividade.get("id"),
        "idCard": dadosAtividade.get("idCard") or idCard,
        "dia": dataAtividade.strftime("%Y-%m-%d"),
        "hora": dataAtividade.strftime("%H:%M"),
        "descricao": limparTexto(dadosAtividade.get("descricao")),
        "automatico": bool(dadosAtividade.get("automatico")),
        "login": dadosAtividade.get("login"),
        "nome": dadosAtividade.get("nome"),
    }


def lerJsonDoZip(arquivoZip, caminhoInterno):
    conteudo = arquivoZip.read(caminhoInterno)
    return json.loads(conteudo.decode("utf-8-sig"))


def lerAtividadesBrutas(arquivoZip, caminhoInterno):
    conteudo = arquivoZip.read(caminhoInterno).decode("utf-8-sig", errors="replace")
    try:
        return json.loads(conteudo)
    except ValueError:
        pass

    conteudoCorrigido = re.sub(r"\\(?![\"\\/bfnrtu])", r"\\\\", conteudo)
    try:
        return json.loads(conteudoCorrigido)
    except ValueError:
        return []


def lerArquivoCodetask(caminhoZip):
    try:
        arquivoZip = zipfile.ZipFile(caminhoZip)
    except (IOError, OSError, zipfile.BadZipfile) as erro:
        raise ErroArquivoCodetask("Não foi possível abrir \"{0}\": {1}".format(caminhoZip, erro))

    with arquivoZip:
        nomesEntradas = arquivoZip.namelist()
        entradasCard = [nome for nome in nomesEntradas if nome.endswith("/card.json") or nome == "card.json"]
        if not entradasCard:
            raise ErroArquivoCodetask("Nenhum card.json encontrado em \"{0}\"".format(caminhoZip))

        exportadoEm = ""
        entradasIndice = [nome for nome in nomesEntradas if nome.endswith("indice.json")]
        if entradasIndice:
            try:
                exportadoEm = lerJsonDoZip(arquivoZip, entradasIndice[0]).get("exportadoEm") or ""
            except ValueError:
                exportadoEm = ""

        cards = []
        avisos = []
        for entradaCard in entradasCard:
            try:
                dadosCard = lerJsonDoZip(arquivoZip, entradaCard)
            except ValueError as erro:
                avisos.append("Card ignorado ({0}): {1}".format(entradaCard, erro))
                continue

            atividadesOriginais = dadosCard.get("atividades") or []
            if not atividadesOriginais:
                entradaBruta = entradaCard[: -len("card.json")] + "atividades-bruto.txt"
                if entradaBruta in nomesEntradas:
                    atividadesOriginais = lerAtividadesBrutas(arquivoZip, entradaBruta)

            card = montarCard(dadosCard)
            atividades = []
            for dadosAtividade in atividadesOriginais:
                atividade = montarAtividade(dadosAtividade, card["id"])
                if atividade is not None:
                    atividades.append(atividade)

            cards.append({"card": card, "atividades": atividades})

    return {"exportadoEm": exportadoEm, "cards": cards, "avisos": avisos}


def consolidarArquivosCodetask(caminhosZip):
    cardsPorId = {}
    exportacaoPorCard = {}
    atividadesPorId = {}
    avisos = []

    for caminhoZip in caminhosZip:
        resultado = lerArquivoCodetask(caminhoZip)
        avisos.extend(resultado["avisos"])
        exportadoEm = resultado["exportadoEm"]

        for item in resultado["cards"]:
            card = item["card"]
            idCard = card["id"]
            if idCard in cardsPorId and exportacaoPorCard[idCard] > exportadoEm:
                continue

            cardsPorId[idCard] = card
            exportacaoPorCard[idCard] = exportadoEm
            for atividade in item["atividades"]:
                chave = atividade["id"] if atividade["id"] is not None else (idCard, atividade["dia"], atividade["hora"], atividade["descricao"])
                atividadesPorId[chave] = atividade

    atividades = sorted(atividadesPorId.values(), key=lambda atividade: (atividade["dia"], atividade["hora"]))
    return {"cards": cardsPorId, "atividades": atividades, "avisos": avisos}


def identificarUsuarioPrincipal(cards):
    contagem = {}
    for card in cards.values():
        for desenvolvedor in card["desenvolvedores"]:
            login = desenvolvedor.get("login")
            if login:
                contagem[login] = contagem.get(login, 0) + 1

    if not contagem:
        return None
    return max(contagem, key=contagem.get)
