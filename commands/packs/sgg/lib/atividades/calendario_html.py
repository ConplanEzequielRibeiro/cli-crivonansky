import io
import json
import os
from datetime import datetime


NOME_ARQUIVO_SAIDA = "acompanhamento-atividades.html"
CAMINHO_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")


def serializarParaScript(dados):
    conteudoJson = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    return conteudoJson.replace("</", "<\\/").replace("<!--", "<\\!--")


def gerarCalendarioHtml(cards, atividades, commits, usuario, pastaSaida):
    with io.open(CAMINHO_TEMPLATE, "r", encoding="utf-8") as arquivoTemplate:
        template = arquivoTemplate.read()

    dados = {
        "geradoEm": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "usuario": usuario,
        "cards": dict((str(idCard), card) for idCard, card in cards.items()),
        "atividades": atividades,
        "commits": commits,
    }

    if not os.path.isdir(pastaSaida):
        os.makedirs(pastaSaida)

    caminhoSaida = os.path.join(pastaSaida, NOME_ARQUIVO_SAIDA)
    with io.open(caminhoSaida, "w", encoding="utf-8") as arquivoSaida:
        arquivoSaida.write(template.replace("__DADOS_JSON__", serializarParaScript(dados)))

    return caminhoSaida
