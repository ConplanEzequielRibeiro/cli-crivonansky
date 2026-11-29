"""Prompt curto por capacidade do harness."""

from __future__ import annotations

from . import packs


def render(capability: str, config: dict | None = None) -> str:
    """Prompt do LLM para uma capacidade (``exec``, ``patch``...) ou para o pack."""
    target = packs.BY_KEY.get(capability) or packs.BY_NAME.get(capability)
    if target is None:
        target = packs.harness_manifest()
        key = "harness"
        title = "o pack `/harness`"
        hint = "`/harness run <tarefa>`"
    else:
        key = target.KEY
        title = f"a capacidade `{key}` do `/harness`"
        hint = f"`/harness run <tarefa>` (ou `--capability {key}`)"

    tasks = "\n".join(f"- `{task}`" for task in target.TASKS)
    core = ", ".join(f"`{task}`" for task in packs.CORE_TASKS)
    policy = (config or {}).get("policy") or {}
    denied_list = policy.get("llm_denied_tasks")
    if denied_list is None:
        denied_list = target.DEFAULT_LLM_DENIED
    denied = ", ".join(str(item) for item in denied_list) or "(nenhuma)"

    text = (
        f"Você está usando {title} do harness local.\n"
        f"{target.DESCRIPTION}\n\n"
        "Para pedir uma ação, responda com UM bloco:\n\n"
        "```crivonansky\n"
        "harness: 1\n"
        "task: <tarefa>\n"
        "params: { ... }\n"
        "```\n\n"
        f"Tarefas da capacidade:\n{tasks}\n\n"
        f"Tarefas de core disponíveis: {core}.\n"
        f"Blocos do LLM não executam: {denied}.\n"
        f"Na CLI: {hint}.\n"
        "Escritas pedem confirmação; resultados vêm no bloco ```crivonansky-result.\n"
    )

    if key == "cli":
        from commands.complements.harness_cli.tasks.cli import prompt_text

        text += prompt_text(config or {})

    return text
