import sys
import types

from commands.packs.sgg.handlers import atividades
from tests.sgg.helpers import call


def test_atividades_exige_alguma_entrada():
    (ok, dados), saida = call("atividades", [])

    assert ok is False
    assert "informe" in dados["error"]
    assert "Informe --codetask-files" in saida


def test_atividades_arquivo_inexistente(tmp_path):
    ausente = str(tmp_path / "nada.zip")
    (ok, dados), _ = call("atividades", ["--codetask-files", ausente])

    assert ok is False
    assert dados["arquivosInexistentes"] == [ausente]


def test_caminhos_aceita_virgula_ponto_e_virgula_e_repeticao(tmp_path):
    a, b, c = (str(tmp_path / n) for n in ("a.zip", "b.zip", "c.zip"))
    (ok, dados), _ = call(
        "atividades", ["--codetask-files", f"{a};{b}", "--codetask-files", c, "--git-log-csv", a]
    )

    assert ok is False
    assert dados["arquivosInexistentes"] == [a, b, c, a]


def test_pdf_sem_dependencia_orienta_a_instalacao(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "pymupdf4llm", None)
    (ok, dados), saida = call("pdf-to-md", ["--input", str(tmp_path / "x.pdf")])

    assert ok is False
    assert dados["extra"] == "pymupdf4llm"
    assert "pip install pymupdf4llm" in saida


def _fake_pymupdf(monkeypatch, chamadas):
    module = types.ModuleType("pymupdf4llm")

    def to_markdown(path, **kwargs):
        chamadas.append((path, kwargs))
        return "# titulo\n"

    module.to_markdown = to_markdown
    monkeypatch.setitem(sys.modules, "pymupdf4llm", module)


def test_pdf_converte_e_grava_o_markdown(monkeypatch, tmp_path):
    chamadas = []
    _fake_pymupdf(monkeypatch, chamadas)
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(b"%PDF")

    (ok, dados), _ = call("pdf-to-md", ["--input", str(pdf), "--pages", "1,3"])

    assert ok is True
    assert (tmp_path / "manual.md").read_text(encoding="utf-8") == "# titulo\n"
    assert chamadas[0][1]["pages"] == [0, 2]
    assert dados["file"].endswith("manual.md")


def test_pdf_com_imagens_cria_pasta_de_assets(monkeypatch, tmp_path):
    chamadas = []
    _fake_pymupdf(monkeypatch, chamadas)
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(b"%PDF")

    (ok, dados), _ = call("pdf-to-md", ["--input", str(pdf), "--write-images"])

    assert ok is True
    assert (tmp_path / "manual_assets").is_dir()
    assert chamadas[0][1]["write_images"] is True


def test_pdf_rejeita_extensao_e_paginas_invalidas(monkeypatch, tmp_path):
    _fake_pymupdf(monkeypatch, [])
    txt = tmp_path / "x.txt"
    txt.write_text("x", encoding="utf-8")
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF")

    assert call("pdf-to-md", ["--input", str(txt)])[0][0] is False
    assert call("pdf-to-md", ["--input", str(pdf), "--pages", "a,b"])[0][0] is False
    assert call("pdf-to-md", ["--input", str(tmp_path / "ausente.pdf")])[0][0] is False
