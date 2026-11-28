"""Manifesto leve do pack harness_cli; não importa handlers no topo."""

NAME = "harness_cli"
COMMAND = "harness-cli"
DESCRIPTION = "CLI: executa comandos do Crivonansky com política, confirmação e redact"

TASKS = ['cli:run', 'cli:list']
SHORTCUTS = {'list': 'cli:list'}
DEFAULT_LLM_DENIED = []


def load_tasks():
    """Importa os handlers deste pack (lazy)."""
    from .tasks import cli  # noqa: F401


def prompt_extra(config):
    """Texto acrescentado ao prompt do pack: comandos liberados e suas classificações."""
    from .tasks.cli import prompt_text

    return prompt_text(config or {})
