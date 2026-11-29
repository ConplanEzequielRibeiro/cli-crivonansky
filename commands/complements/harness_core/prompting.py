"""Prompt curto do pack de mapeamento para o LLM."""

from __future__ import annotations

from . import packs


def render(config: dict | None = None) -> str:
    """Prompt do LLM para o pack (tarefas, política e contrato de bloco)."""
    manifest = packs.harness_manifest()
    tasks = "\n".join(f"- `{task}`" for task in manifest.TASKS)
    core = ", ".join(f"`{task}`" for task in packs.CORE_TASKS)
    policy = (config or {}).get("policy") or {}
    denied = ", ".join(str(item) for item in policy.get("llm_denied_tasks") or []) or "(nenhuma)"

    return (
        "Você está usando o pack `/harness` do harness local.\n"
        f"{manifest.DESCRIPTION}\n\n"
        "Para pedir uma ação, responda com UM bloco:\n\n"
        "```crivonansky\n"
        "harness: 1\n"
        "task: <tarefa>\n"
        "params: { ... }\n"
        "```\n\n"
        f"Tarefas de mapeamento:\n{tasks}\n\n"
        f"Tarefas de core disponíveis: {core}.\n"
        f"Blocos do LLM não executam: {denied}.\n"
        "Na CLI: `/harness run <tarefa>`.\n"
        "Escritas pedem confirmação; resultados vêm no bloco ```crivonansky-result.\n"
    )
