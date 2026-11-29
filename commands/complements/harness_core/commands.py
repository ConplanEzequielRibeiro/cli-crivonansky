"""Implementação dos subcomandos do ``/harness``.

Sem despacho: cada função executa uma parte do contrato e devolve o
``(sucesso, dados)`` esperado pelos handlers. O despacho é o ``PackCommand``
do core.
"""

from __future__ import annotations

from . import packs


# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
def _load_config(config_path: str | None) -> dict | None:
    """Config do harness ou ``None`` quando ainda não foi instalado."""
    try:
        from .config import load_config

        return load_config(config_path)
    except Exception:  # noqa: BLE001 - instalação incompleta é tratada adiante
        return None


def enabled(pack_id: str, config_path: str | None = None) -> bool:
    """``plugins.harness.enabled``; ``core`` sempre ligado."""
    if pack_id == packs.CORE:
        return True
    config = _load_config(config_path)
    if config is None:
        return True
    return packs.is_enabled(config, pack_id)


def _disabled(pack_id: str) -> tuple[bool, dict]:
    print(f"[{packs.pack_label(pack_id)}] desabilitado em plugins.harness.enabled=false")
    return False, {"error": "plugin desabilitado"}


# ---------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------
def _engine(
    pack_id: str,
    config_path: str | None = None,
    yes: bool = False,
    dry_run: bool = False,
    no_clipboard: bool = False,
):
    from .engine import HarnessEngine

    return HarnessEngine(
        config_path=config_path,
        interactive=True,
        yes=yes,
        dry_run=dry_run,
        sinks=["stdout"] if no_clipboard else None,
        pack=pack_id,
    )


def _yaml_missing() -> str | None:
    """Mensagem quando PyYAML não está no interpretador atual (protocolo/blocos)."""
    from .bootstrap import hint, missing

    absent = missing(("yaml",))
    return hint(absent) if absent else None


def run_task(
    pack_id: str,
    config_path: str | None,
    task: str,
    params: dict | None,
    yes: bool = False,
    dry_run: bool = False,
    no_clipboard: bool = False,
) -> tuple[bool, dict]:
    """Executa uma tarefa do catálogo pelo engine."""
    problem = _yaml_missing()
    if problem:
        print(f"[harness] {problem}")
        return False, {"error": problem}

    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    import yaml

    engine = _engine(
        pack_id,
        config_path,
        yes=yes,
        dry_run=dry_run,
        no_clipboard=no_clipboard,
    )
    block = {"harness": 1, "task": task, "params": params or {}}
    raw = yaml.safe_dump(block, allow_unicode=True, sort_keys=False)
    _text, status = engine.handle_block(raw, yes_allowed=True)
    return status == "success", {"status": status}


# ---------------------------------------------------------------------------
# Relatórios
# ---------------------------------------------------------------------------
def list_tasks(
    pack_id: str,
    config_path: str | None = None,
) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    from .catalog import all_tasks, load_tasks

    load_tasks()
    count = 0
    for spec in all_tasks():
        marker = " [core]" if spec.pack == packs.CORE else ""
        print(f"{spec.name:<14} [{spec.intent:<5}] {spec.description}{marker}")
        count += 1
    return True, {"count": count}


def list_runs(
    pack_id: str, config_path: str | None, last: int = 10
) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    engine = _engine(pack_id, config_path)
    records = engine.runs.last(int(last))
    for record in records:
        print(
            f"{record.get('id')}  {record.get('task'):<12} "
            f"{record.get('status'):<8} {record.get('duration_ms')}ms"
        )
    return True, {"count": len(records)}


def render_prompt(
    pack_id: str,
    config_path: str | None,
    no_clipboard: bool = False,
) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)
    return run_task(pack_id, config_path, "prompt", {}, no_clipboard=no_clipboard)
