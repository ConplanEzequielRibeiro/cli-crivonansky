import os
import re
import subprocess
import tempfile

regexToken = r"""'([^']|'')*'|"[^"]*"|`[^`]*`|[^[:space:],.()=<>!'"`;+*/|&-]+|<>|<=|>=|!=|[^[:space:]]"""
limiarPadrao = 0.8
tamanhoContexto = 40
tempoLimiteGit = 60


class FalhaEntrada(Exception):
    pass


def pareceUtf8(conteudo: bytes) -> bool:
    try:
        conteudo.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def lerSqlIso88591(caminho: str, nome: str) -> str:
    try:
        with open(caminho, "rb") as arquivo:
            conteudo = arquivo.read()
    except OSError as erro:
        raise FalhaEntrada(f"{nome}: não foi possível ler o arquivo ({erro})")

    if conteudo.startswith(b"\xef\xbb\xbf"):
        raise FalhaEntrada(f"{nome}: arquivo com BOM UTF-8, esperado ISO-8859-1")
    if re.search(rb"[\x80-\x9f]", conteudo):
        raise FalhaEntrada(f"{nome}: contém bytes 0x80-0x9F, que não são caracteres ISO-8859-1 (provável UTF-8 ou Windows-1252)")
    if re.search(rb"[\x80-\xff]", conteudo) and pareceUtf8(conteudo):
        raise FalhaEntrada(f"{nome}: o arquivo está em UTF-8, esperado ISO-8859-1")
    if re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", conteudo):
        raise FalhaEntrada(f"{nome}: contém caracteres de controle inválidos")

    texto = conteudo.decode("latin-1")
    if texto.endswith("\r\n"):
        texto = texto[:-2]
    elif texto.endswith("\n"):
        texto = texto[:-1]

    if "\r" in texto or "\n" in texto:
        raise FalhaEntrada(f"{nome}: o SQL deve estar em uma única linha")
    if not texto.strip():
        raise FalhaEntrada(f"{nome}: arquivo vazio")
    return texto


def gravarUtf8(caminho: str, texto: str) -> None:
    with open(caminho, "wb") as arquivo:
        arquivo.write((texto + "\n").encode("utf-8"))


def executarGitDiff(textoDestino: str, textoOrigem: str) -> list[str]:
    with tempfile.TemporaryDirectory() as diretorio:
        caminhoDestino = os.path.join(diretorio, "destino.sql")
        caminhoOrigem = os.path.join(diretorio, "origem.sql")
        gravarUtf8(caminhoDestino, textoDestino)
        gravarUtf8(caminhoOrigem, textoOrigem)
        comando = [
            "git", "-c", "core.quotepath=false", "diff", "--no-index", "--no-color", "--no-ext-diff", "--no-textconv",
            "--word-diff=porcelain", f"--word-diff-regex={regexToken}", "-U0", caminhoDestino, caminhoOrigem,
        ]
        try:
            resultado = subprocess.run(
                comando,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=tempoLimiteGit,
            )
        except subprocess.TimeoutExpired:
            raise FalhaEntrada(f"o git diff excedeu o tempo limite de {tempoLimiteGit} segundos")
        except OSError as erro:
            raise FalhaEntrada(f"não foi possível executar o git ({erro})")

    if resultado.returncode > 1:
        mensagem = resultado.stderr.decode("utf-8", errors="replace").strip() or "sem mensagem"
        raise FalhaEntrada(f"o git diff terminou com erro, código {resultado.returncode} ({mensagem})")
    return resultado.stdout.decode("utf-8", errors="replace").splitlines()


def contarVisiveis(texto: str) -> int:
    return len(re.sub(r"\s", "", texto))


def levantarModificacoes(linhasDiff: list[str]) -> tuple[list[dict], float]:
    modificacoes = []
    bloco = None
    historico = ""
    preservados = 0
    removidos = 0
    dentroHunk = False

    for linha in linhasDiff:
        if linha.startswith("@@"):
            dentroHunk = True
            continue
        if not dentroHunk or not linha or linha.startswith("~"):
            continue

        marcador, texto = linha[0], linha[1:]
        if marcador == " ":
            bloco = None
            preservados += contarVisiveis(texto)
            historico = (historico + texto)[-tamanhoContexto:]
            continue

        if bloco is None:
            bloco = {"contexto": historico, "removido": "", "incluido": ""}
            modificacoes.append(bloco)

        if marcador == "-":
            bloco["removido"] += texto
            removidos += contarVisiveis(texto)
            historico = (historico + texto)[-tamanhoContexto:]
            continue
        if marcador == "+":
            bloco["incluido"] += texto

    total = preservados + removidos
    preservacao = preservados / total if total else 1.0
    return modificacoes, preservacao


def compararArquivos(caminhoOrigem: str, caminhoDestino: str, limiar: float = limiarPadrao) -> dict:
    textoOrigem = lerSqlIso88591(caminhoOrigem, "origem")
    textoDestino = lerSqlIso88591(caminhoDestino, "destino")
    modificacoes, preservacao = levantarModificacoes(executarGitDiff(textoDestino, textoOrigem))

    resultado = {
        "status": "sem_alteracoes",
        "preservacao": round(preservacao, 4),
        "limiar": limiar,
        "inclusoes": [modificacao for modificacao in modificacoes if not modificacao["removido"]],
        "conflitos": [modificacao for modificacao in modificacoes if modificacao["removido"]],
    }
    if not modificacoes:
        return resultado
    if preservacao < limiar:
        resultado["status"] = "incompativel"
        return resultado
    resultado["status"] = "revisar" if resultado["conflitos"] else "sem_conflitos"
    return resultado
