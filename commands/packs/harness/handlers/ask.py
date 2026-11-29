"""Handler do ``/harness ask``: monta o prompt com o contexto pedido."""

from __future__ import annotations


def run(pack, args):
    return ask(
        args.get("config"),
        args["question"],
        args.get("context"),
        args.get("budget"),
        args.get("no_clipboard", False),
    )


def ask(config_path, question, context=None, budget=None, no_clipboard=False):
    from commands.complements.harness import asking, briefing, manifest
    from commands.complements.harness_core import redact
    from commands.complements.harness_core.catalog import get_task
    from commands.complements.harness_core.engine import HarnessEngine
    from commands.complements.harness_core.task_types import TaskContext

    engine = HarnessEngine(config_path=config_path, interactive=True)
    output_cfg = engine.config.get("output") or {}
    context = context or str(output_cfg.get("ask_context") or asking.DEFAULT_CONTEXT)
    if budget is None and output_cfg.get("ask_budget"):
        budget = int(output_cfg["ask_budget"])
    chars_per_token = int(
        output_cfg.get("token_chars") or asking.DEFAULT_CHARS_PER_TOKEN
    )
    wanted = {item.strip() for item in context.split(",") if item.strip()}

    ctx = TaskContext(
        config=engine.config,
        workspace=engine.workspace,
        run_dir=engine.workspace,
    )

    sections = []

    # `notes` foi removido na R0.5; contextos antigos são ignorados.
    try:
        anchor = briefing.detect_anchor(ctx, question)
        if anchor:
            packet = briefing.build(
                ctx,
                {**anchor, "max_paths": 8, "budget": min(budget or 3000, 3000)},
            )
            if not packet.get("error") and packet.get("read_first"):
                sections.append(
                    ("brief", "Brief (âncora detectada)", briefing.render(packet))
                )
    except Exception:  # noqa: BLE001 - brief é complementar
        pass

    if "map" in wanted:
        sections.append(("map", "Mapa do código", map_context(engine)))

    if "skeleton" in wanted:
        sections.append(("skeleton", "Esqueleto do projeto", skeleton_context(engine)))

    if "rag" in wanted:
        spec = get_task("rag:search")
        if spec is not None:
            result = spec.handler(ctx, {"query": question, "top_k": 5})
            sections.append(("rag", "Contexto do RAG", result.details or result.summary))

    if "code" in wanted:
        symbol = identifier(question)
        spec = get_task("code:search")
        if spec is not None and symbol:
            result = spec.handler(ctx, {"pattern": symbol, "max_results": 10})
            sections.append(("code", "Ocorrências no código", result.details))
        else:
            sections.append(
                (
                    "code",
                    "Ocorrências no código",
                    "(nenhum identificador reconhecido na pergunta; use code:search)",
                )
            )

    if "db" in wanted:
        sections.append(("db", "Contexto do banco", db_context(engine)))

    if "docs" in wanted:
        sections.append(("docs", "Documentação importada", docs_context(engine)))

    prompt, usage = asking.fit_sections(question, sections, budget, chars_per_token)

    try:
        warn = manifest.warning(manifest.verify(ctx))
        if warn:
            prompt = f"> {warn}\n\n{prompt}"
    except Exception:  # noqa: BLE001 - aviso é complementar
        pass

    policy = redact.get_policy(engine.config)
    if redact.applies(policy, "ask"):
        prompt, stats = redact.redact_text(prompt, policy)
        if stats:
            prompt += f"\n\n[redact: {redact.format_stats(stats)}]\n"

    copied = False
    if not no_clipboard:
        try:
            import pyperclip

            pyperclip.copy(prompt)
            copied = True
        except Exception:  # noqa: BLE001 - clipboard é best-effort
            copied = False

    print(prompt)
    return True, {"copied": copied}


def db_context(engine, max_chars: int = 8000) -> str:
    """Resumo compacto do schema-catalog.json para o contexto do prompt."""
    import json
    import os

    from commands.complements.harness_core.formatter import cut_head

    path = os.path.join(engine.workspace, "knowledge", "db", "schema-catalog.json")
    if not os.path.isfile(path):
        return "(schema-catalog.json não encontrado; rode db:snapshot)"

    try:
        with open(path, "r", encoding="utf-8") as fh:
            catalog = json.load(fh)
    except (OSError, ValueError) as exc:  # noqa: BLE001
        return f"(falha ao ler o catálogo: {exc})"

    blocks = []
    for table in catalog.get("tables") or []:
        name = table.get("name", "?")
        columns = table.get("columns") or []
        cols = ", ".join(
            f"{column.get('name', '?')} {column.get('type', '?')}".rstrip()
            for column in columns
        )
        block = [f"### {name}", ""]
        if table.get("comment"):
            block.extend([f"_{table['comment']}_", ""])
        block.append(cols)
        blocks.append("\n".join(block))

    if not blocks:
        return "(nenhuma tabela no schema-catalog.json)"

    text = "\n\n".join(blocks)
    if len(text) > max_chars:
        text, _omitted = cut_head(
            text,
            max_chars,
            hint="Use `db:schema table=<nome>` para uma tabela específica.",
        )
    return text


def map_context(engine, max_chars: int = 20000) -> str:
    """Injeta o MAP.md (um índice por diretório) no prompt."""
    import os

    from commands.complements.harness_core.formatter import cut_head

    path = os.path.join(engine.workspace, "knowledge", "skeleton", "MAP.md")
    if not os.path.isfile(path):
        return "(MAP.md não encontrado; rode `code:skeleton`)"
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:  # noqa: BLE001
        return f"(falha ao ler o mapa: {exc})"
    if len(text) > max_chars:
        text, _omitted = cut_head(
            text,
            max_chars,
            hint="Use `code:skeleton level=dir path=<diretório>`.",
        )
    return text


def skeleton_context(engine, max_chars: int = 20000) -> str:
    """Injeta o SKELETON.md (mapa leve) no prompt."""
    import os

    from commands.complements.harness_core.formatter import cut_head

    path = os.path.join(engine.workspace, "knowledge", "skeleton", "SKELETON.md")
    if not os.path.isfile(path):
        return "(SKELETON.md não encontrado; rode `code:skeleton`)"
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:  # noqa: BLE001
        return f"(falha ao ler o esqueleto: {exc})"
    if len(text) > max_chars:
        text, _omitted = cut_head(
            text,
            max_chars,
            hint="Use `code:skeleton level=map` ou `level=dir path=<diretório>`.",
        )
    return text


def docs_context(engine, max_chars: int = 4000) -> str:
    """Lista os manuais/tickets importados (o texto vem do RAG ou do arquivo)."""
    import json
    import os

    from commands.complements.harness_core.formatter import cut_head

    path = os.path.join(engine.workspace, "knowledge", "docs", "manifest.json")
    if not os.path.isfile(path):
        return "(documentação não importada; rode `docs:import`)"
    try:
        with open(path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, ValueError) as exc:  # noqa: BLE001
        return f"(falha ao ler o manifesto: {exc})"

    items = manifest.get("files") or manifest.get("manuals") or []
    if isinstance(items, dict):
        items = list(items)
    lines = [f"- `{item}`" for item in items[:40]]
    if not lines:
        return "(nenhum arquivo no manifesto)"
    text = "\n".join(lines)
    if len(text) > max_chars:
        text, _omitted = cut_head(
            text, max_chars, hint="Use `rag:search` para localizar um manual."
        )
    return text


def identifier(question: str) -> str | None:
    """Primeiro candidato a símbolo/tabela na pergunta (para o code:search)."""
    import re

    stop = {
        "como", "onde", "qual", "quais", "para", "pelo", "pela", "este",
        "esta", "isso", "quando", "funciona", "sistema", "tabela", "codigo",
        "código",
    }
    candidates = [
        token
        for token in re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", question)
        if token.lower() not in stop
    ]
    if not candidates:
        return None
    candidates.sort(
        key=lambda token: (
            "_" in token or any(char.isupper() for char in token[1:]),
            len(token),
        ),
        reverse=True,
    )
    return candidates[0]
