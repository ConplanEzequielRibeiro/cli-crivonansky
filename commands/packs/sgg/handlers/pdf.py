"""``/sgg pdf-to-md``: converte um PDF para Markdown com PyMuPDF4LLM."""

from __future__ import annotations

from pathlib import Path


def run(pack, parsed):
    try:
        import pymupdf4llm
    except ImportError:
        print("[red]Dependência não encontrada: pip install pymupdf4llm pymupdf[/red]")
        return False, {"error": "pymupdf4llm ausente", "extra": "pymupdf4llm"}

    pdf_file = Path(parsed["input"]).expanduser().resolve()
    if not pdf_file.exists():
        print(f"[red]Arquivo não encontrado:[/red] {pdf_file}")
        return False, {"error": f"arquivo não encontrado: {pdf_file}"}
    if pdf_file.suffix.lower() != ".pdf":
        print("[red]O arquivo informado não é um PDF[/red]")
        return False, {"error": "o arquivo informado não é um PDF"}

    md_file = (
        Path(parsed["output"]).expanduser().resolve()
        if parsed["output"]
        else pdf_file.with_suffix(".md")
    )

    kwargs = {"show_progress": False}
    pages = parsed["pages"]
    if pages:
        try:
            kwargs["pages"] = [int(page.strip()) - 1 for page in pages.split(",") if page.strip()]
        except ValueError:
            print("[red]Valor inválido para --pages. Exemplo: 1,2,3[/red]")
            return False, {"error": "valor inválido para --pages"}

    write_images = bool(parsed["write_images"])
    assets_dir = None
    try:
        if write_images:
            assets_dir = md_file.parent / f"{md_file.stem}_assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            kwargs["write_images"] = True
            kwargs["image_path"] = str(assets_dir)

        print(f"[yellow]Convertendo:[/yellow] {pdf_file}")
        markdown = pymupdf4llm.to_markdown(str(pdf_file), **kwargs)

        md_file.parent.mkdir(parents=True, exist_ok=True)
        md_file.write_text(markdown, encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 - qualquer falha do conversor vira resultado
        print(f"[red]Erro ao converter PDF:[/red] {exc}")
        return False, {"error": str(exc)}

    print(f"[green]Markdown gerado com sucesso:[/green] {md_file}")
    data = {"file": str(md_file)}
    if assets_dir is not None:
        print(f"[green]Imagens exportadas para:[/green] {assets_dir}")
        data["assets"] = str(assets_dir)
    return True, data
