"""Prompt curto por pack para os comandos fora do mapeamento."""

from . import packs


def render(pack: str, config: dict | None = None) -> str:
    manifest = packs.manifests()[pack]
    tasks = "\n".join(f"- `{task}`" for task in manifest.TASKS)
    core = ", ".join(f"`{task}`" for task in packs.CORE_TASKS)
    policy = (config or {}).get("policy") or {}
    denied_list = policy.get("llm_denied_tasks")
    if denied_list is None:
        denied_list = manifest.DEFAULT_LLM_DENIED
    denied = ", ".join(str(item) for item in denied_list) or "(nenhuma)"
    text = (
        f"Você está usando o plugin `/{manifest.COMMAND}` do harness local.\n"
        f"{manifest.DESCRIPTION}\n\n"
        "Para pedir uma ação, responda com UM bloco:\n\n"
        "```crivonansky\n"
        "harness: 1\n"
        "task: <tarefa>\n"
        "params: { ... }\n"
        "```\n\n"
        f"Tarefas do pack:\n{tasks}\n\n"
        f"Tarefas de core disponíveis: {core}.\n"
        f"Blocos do LLM não executam: {denied}.\n"
        "Escritas pedem confirmação; resultados vêm no bloco ```crivonansky-result.\n"
    )

    extra = getattr(manifest, "prompt_extra", None)
    if extra is not None:
        try:
            text += extra(config or {})
        except Exception:  # noqa: BLE001 - o complemento nunca impede o prompt
            pass
    return text
