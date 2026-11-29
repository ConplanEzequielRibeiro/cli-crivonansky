"""Metadados das capacidades do harness.

Depois do F4 só ``/harness`` é registrado. As capacidades abaixo deixam de ser
comandos e passam a escopar política (negações ao LLM), ownership de tarefa e o
prompt. São dados puros: nenhum handler é importado aqui.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Capability:
    """Uma capacidade do harness (execução, patch, estado...)."""

    NAME: str
    KEY: str
    COMMAND: str
    DESCRIPTION: str
    TASKS: tuple[str, ...]
    DEFAULT_LLM_DENIED: tuple[str, ...] = ()


CAPABILITIES = (
    Capability(
        NAME="harness_exec",
        KEY="exec",
        COMMAND="harness-exec",
        DESCRIPTION="Execução: shell, Python, Docker, git e logs",
        TASKS=("shell:run", "py:run", "docker:exec", "logs:tail", "git:run"),
        DEFAULT_LLM_DENIED=("shell:run", "py:run", "docker:exec", "git:run"),
    ),
    Capability(
        NAME="harness_patch",
        KEY="patch",
        COMMAND="harness-patch",
        DESCRIPTION="Patch: aplicação de diff preservando encoding/CRLF/BOM",
        TASKS=("patch:apply",),
        DEFAULT_LLM_DENIED=("patch:apply",),
    ),
    Capability(
        NAME="harness_validate",
        KEY="validate",
        COMMAND="harness-validate",
        DESCRIPTION="Validação: pipelines test:run, verify e lint",
        TASKS=("test:run", "verify", "lint"),
    ),
    Capability(
        NAME="harness_state",
        KEY="state",
        COMMAND="harness-state",
        DESCRIPTION="Estado: continuidade de tarefa entre conversas",
        TASKS=("state:save", "state:load", "state:list"),
    ),
    Capability(
        NAME="harness_watch",
        KEY="watch",
        COMMAND="harness-watch",
        DESCRIPTION="Monitores: clipboard e pasta de downloads",
        TASKS=("watch:clip", "watch:downloads"),
        DEFAULT_LLM_DENIED=("watch:clip", "watch:downloads"),
    ),
    Capability(
        NAME="harness_clean",
        KEY="clean",
        COMMAND="harness-clean",
        DESCRIPTION="Limpeza: artefatos regeráveis e execuções antigas",
        TASKS=("clean:artifacts", "clean:runs"),
        DEFAULT_LLM_DENIED=("clean:artifacts", "clean:runs"),
    ),
    Capability(
        NAME="harness_cli",
        KEY="cli",
        COMMAND="harness-cli",
        DESCRIPTION="CLI: executa comandos do Crivonansky com política, confirmação e redact",
        TASKS=("cli:run", "cli:list"),
    ),
)

NAMES = tuple(capability.NAME for capability in CAPABILITIES)
KEYS = tuple(capability.KEY for capability in CAPABILITIES)
BY_NAME = {capability.NAME: capability for capability in CAPABILITIES}
BY_KEY = {capability.KEY: capability for capability in CAPABILITIES}


def owner_of(task: str) -> str | None:
    """Pack dono da tarefa (capacidade ou ``harness``/``core``)."""
    for capability in CAPABILITIES:
        if task in capability.TASKS:
            return capability.NAME
    return None
