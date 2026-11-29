"""Execução de comandos do CLI pelo servidor MCP.

O MCP conversa com o CLI por subprocesso: uma chamada nova por requisição
(isolamento de estado, stdout/stderr capturados) e o mesmo contrato do modo
não interativo de ``crivonansky.py``.
"""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _default_python() -> str:
    if os.name == "nt":
        candidate = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
    else:
        candidate = os.path.join(ROOT, ".venv", "bin", "python")
    return candidate if os.path.isfile(candidate) else sys.executable


PYTHON = os.environ.get("CRIVONANSKY_PYTHON") or _default_python()
CLI = os.environ.get("CRIVONANSKY_CLI") or os.path.join(ROOT, "crivonansky.py")
CWD = os.environ.get("CRIVONANSKY_CWD") or ROOT


def truncate(text: str, max_chars: int) -> str:
    """Corta o texto no orçamento, preferindo quebrar em linha."""
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    newline = cut.rfind("\n")
    if newline > max_chars * 0.8:
        cut = cut[:newline]
    remaining = len(text) - len(cut)
    return (
        cut
        + f"\n\n[truncado: {remaining} caractere(s); reduza com parâmetros "
        "específicos ou aumente mcp.max_chars]"
    )


def invoke(
    argv: list[str],
    *,
    timeout: float,
    max_chars: int,
    cwd: str | None = None,
    stdin_text: str | None = None,
) -> tuple[str, bool]:
    """Roda ``crivonansky.py <argv>`` e devolve ``(texto, is_error)``."""
    base = [PYTHON, CLI, *argv]
    environment = os.environ.copy()
    environment.setdefault("PYTHONIOENCODING", "utf-8")

    try:
        process = subprocess.run(
            base,
            cwd=cwd or CWD,
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=environment,
        )
    except subprocess.TimeoutExpired:
        return (
            f"timeout após {timeout:g}s ao executar `{' '.join(argv)}`; "
            "aumente mcp.timeout ou use parâmetros mais específicos.",
            True,
        )
    except OSError as exc:
        return f"falha ao executar o CLI ({PYTHON}): {exc}", True

    stdout = (process.stdout or "").strip()
    stderr = (process.stderr or "").strip()
    text = stdout or ("(sem saída)" if process.returncode == 0 else "")
    if stderr and (process.returncode != 0 or not stdout):
        text = (text + "\n\n[stderr]\n" + stderr).strip()
    if process.returncode != 0 and not text:
        text = f"exit code {process.returncode}: {stderr or 'sem detalhes'}"

    return truncate(text, max_chars), process.returncode != 0
