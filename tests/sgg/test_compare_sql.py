import shutil

import pytest

from commands.packs.sgg.lib.comparador_sql import FalhaEntrada, compararArquivos
from tests.sgg.helpers import call

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git não encontrado no PATH")

sqlDestino = (
    "select f.id, f.nome as funcionario, f.rg, if(f.candidato = 's', 'Sim', 'Não') as candidato, "
    "if(matricula, 'Sim', 'Não') as possui_matricula_esocial, g.nome as grupo "
    "from funcionarios f, clientes c left join grupo g on g.id = c.id_grupo where c.id = f.id_cliente"
)


def gravar(caminhoBase, nome, texto, encoding="latin-1", sufixo="\r\n"):
    caminho = caminhoBase / nome
    caminho.write_bytes((texto + sufixo).encode(encoding))
    return str(caminho)


def executarComando(args):
    return call("compare-sql", args)


def test_sem_alteracoes_ignora_espacos(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    origem = gravar(tmp_path, "origem.sql", sqlDestino.replace(", ", " ,  "))
    assert compararArquivos(origem, destino)["status"] == "sem_alteracoes"


def test_inclusao_nao_gera_conflito(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    origem = gravar(tmp_path, "origem.sql", sqlDestino.replace("if(matricula,", "if(matricula IS NOT NULL AND matricula <> '',"))
    resultado = compararArquivos(origem, destino)
    assert resultado["status"] == "sem_conflitos"
    assert len(resultado["inclusoes"]) == 1
    assert "IS NOT NULL" in resultado["inclusoes"][0]["incluido"]


def test_substituicao_e_remocao_geram_conflito(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    proposto = sqlDestino.replace("'Sim', 'Não') as candidato", "'S', 'N') as candidato").replace(" left join grupo g on g.id = c.id_grupo", "")
    origem = gravar(tmp_path, "origem.sql", proposto)
    resultado = compararArquivos(origem, destino)
    removidos = " ".join(conflito["removido"] for conflito in resultado["conflitos"])
    assert resultado["status"] == "revisar"
    assert "left join grupo" in removidos
    assert "'Sim'" in removidos


def test_sql_diferente_e_incompativel(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    origem = gravar(tmp_path, "origem.sql", "select p.id, count(e.id) as exames from pacientes p left join exames e on e.id_paciente = p.id group by p.id")
    assert compararArquivos(origem, destino)["status"] == "incompativel"


@pytest.mark.parametrize("conteudo, mensagem", [
    (sqlDestino.encode("utf-8"), "UTF-8"),
    (b"\xef\xbb\xbf" + sqlDestino.encode("latin-1"), "BOM"),
    (sqlDestino.replace(" from ", "\r\nfrom ").encode("latin-1"), "única linha"),
    (b"", "vazio"),
    ("select '\u2013' from x".encode("cp1252"), "0x80-0x9F"),
])
def test_entradas_invalidas(tmp_path, conteudo, mensagem):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    origem = tmp_path / "origem.sql"
    origem.write_bytes(conteudo)
    with pytest.raises(FalhaEntrada, match=mensagem):
        compararArquivos(str(origem), destino)


def test_comando_devolve_contrato_e_escapa_markup(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    origem = gravar(tmp_path, "origem.sql", sqlDestino.replace("'Sim', 'Não') as candidato", "'[bold]', 'Não') as candidato"))
    (sucesso, dados), saida = executarComando(["--origem", origem, "--destino", destino])
    assert sucesso is False
    assert dados["status"] == "revisar"
    assert "\\[bold]" in saida


def test_comando_sem_parametros_falha():
    (sucesso, dados), saida = executarComando([])
    assert sucesso is False
    assert dados["status"] == "falha"
    assert "[red]FALHA" in saida


def test_comando_limiar_invalido(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    (sucesso, dados), _ = executarComando(["--origem", destino, "--destino", destino, "--limiar", "2"])
    assert sucesso is False
    assert dados["status"] == "falha"


def test_comando_sem_conflitos_tem_sucesso(tmp_path):
    destino = gravar(tmp_path, "destino.sql", sqlDestino)
    origem = gravar(tmp_path, "origem.sql", sqlDestino.replace("f.rg,", "f.rg, f.cpf,"))
    (sucesso, dados), saida = executarComando(["--origem", origem, "--destino", destino])
    assert sucesso is True
    assert dados["status"] == "sem_conflitos"
    assert "[green]SEM CONFLITOS" in saida
