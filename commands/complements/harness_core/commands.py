"""Implementação dos subcomandos do ``/harness``.

Sem despacho: cada função executa uma parte do contrato e devolve o
``(sucesso, dados)`` esperado pelos handlers. O despacho é o ``PackCommand``
do core; as capacidades (execução, patch, ...) vivem em ``capabilities.py``.
"""

from __future__ import annotations

from . import packs
from .capabilities import BY_KEY


# ---------------------------------------------------------------------------
# Configuração e política de pack
# ---------------------------------------------------------------------------
def _load_config(config_path: str | None) -> dict | None:
    """Config do harness ou ``None`` quando ainda não foi instalado."""
    try:
        from .config import load_config

        return load_config(config_path)
    except Exception:  # noqa: BLE001 - instalação incompleta é tratada adiante
        return None


def enabled(pack_id: str, config_path: str | None = None) -> bool:
    """``plugins.<chave>.enabled``; ``harness`` e ``core`` sempre ligados."""
    if pack_id in ("harness", "core"):
        return True
    config = _load_config(config_path)
    if config is None:
        return True
    return packs.is_enabled(config, pack_id)


def _disabled(pack_id: str) -> tuple[bool, dict]:
    command = packs.pack_command(pack_id) or "harness"
    print(
        f"[{command}] desabilitado em harness.yaml "
        f"(plugins.{packs.config_key(pack_id)}.enabled=false)"
    )
    return False, {"error": "plugin desabilitado"}


def _guard_owner(task: str, config_path: str | None) -> tuple[bool, dict] | None:
    """Recusa a tarefa quando a capacidade dona está desabilitada."""
    owner = packs.owner_of(task)
    if owner and owner not in ("harness", "core"):
        if not enabled(owner, config_path):
            return _disabled(owner)
    return None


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


def _read_source(source: str, path: str | None) -> str:
    if source == "file":
        if not path:
            raise ValueError("informe o caminho com --file")
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    if source == "stdin":
        import sys

        return sys.stdin.read()
    import pyperclip

    return pyperclip.paste()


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

    blocked = _guard_owner(task, config_path)
    if blocked is not None:
        return blocked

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


def exec_blocks(
    pack_id: str,
    config_path: str | None,
    file: str | None = None,
    stdin: bool = False,
    yes: bool = False,
    dry_run: bool = False,
    no_clipboard: bool = False,
    capability: str | None = None,
) -> tuple[bool, dict]:
    """Executa os blocos ``crivonansky`` de uma fonte externa."""
    problem = _yaml_missing()
    if problem:
        print(f"[harness] {problem}")
        return False, {"error": problem}

    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    engine_pack = "harness"
    if capability:
        target = BY_KEY.get(capability)
        if target is None:
            print(f"[harness] capacidade desconhecida: {capability}")
            return False, {
                "error": f"capacidade desconhecida: {capability}",
                "kind": "invalid_value",
                "option": "--capability",
            }
        if not enabled(target.NAME, config_path):
            return _disabled(target.NAME)
        engine_pack = target.NAME

    source = "file" if file else "stdin" if stdin else "clip"
    text = _read_source(source, file)
    engine = _engine(
        engine_pack,
        config_path,
        yes=yes,
        dry_run=dry_run,
        no_clipboard=no_clipboard,
    )
    results, error = engine.handle_text(text, yes_allowed=False)
    if error:
        print(f"[harness] {error}")
        return False, {"error": error}

    statuses = [item["status"] for item in results]
    return all(status == "success" for status in statuses), {
        "count": len(results),
        "statuses": statuses,
    }


# ---------------------------------------------------------------------------
# Relatórios
# ---------------------------------------------------------------------------
def list_tasks(
    pack_id: str,
    config_path: str | None = None,
    capability: str | None = None,
) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    if capability:
        target = BY_KEY.get(capability)
        if target is None:
            print(f"[harness] capacidade desconhecida: {capability}")
            return False, {
                "error": f"capacidade desconhecida: {capability}",
                "kind": "invalid_value",
                "option": "--capability",
            }
        if not enabled(target.NAME, config_path):
            return _disabled(target.NAME)
        allowed = {target.NAME, "core"}
    else:
        allowed = {"harness", "core"} | set(packs.BY_NAME)

    from .catalog import all_tasks, load_tasks

    load_tasks()
    count = 0
    for spec in all_tasks():
        if spec.pack not in allowed:
            continue
        marker = " [core]" if spec.pack == "core" else ""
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
    capability: str | None = None,
) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    if capability:
        target = BY_KEY.get(capability)
        if target is None:
            print(f"[harness] capacidade desconhecida: {capability}")
            return False, {
                "error": f"capacidade desconhecida: {capability}",
                "kind": "invalid_value",
                "option": "--capability",
            }
        if not enabled(target.NAME, config_path):
            return _disabled(target.NAME)
        from .prompting import render

        text = render(capability, _load_config(config_path))
    else:
        return run_task(
            pack_id, config_path, "prompt", {}, no_clipboard=no_clipboard
        )

    if not no_clipboard:
        try:
            import pyperclip

            pyperclip.copy(text)
        except Exception:  # noqa: BLE001 - clipboard é best-effort
            pass
    print(text)
    return True, {"pack": pack_id, "capability": capability}
