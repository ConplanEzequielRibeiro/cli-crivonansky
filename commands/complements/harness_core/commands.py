"""Implementação dos subcomandos dos packs do harness.

Sem despacho: cada função executa uma parte do contrato e devolve o
``(sucesso, dados)`` esperado pelos handlers de ``commands/packs/harness*``.
O despacho é o ``PackCommand`` do core.
"""

from __future__ import annotations

from . import packs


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


def _forward_enabled(config_path: str | None) -> bool:
    """Compatibilidade: encaminhar tarefa de outro dono para o pack dela."""
    config = _load_config(config_path)
    if config is None:
        return True
    return (config.get("compat") or {}).get("forward_legacy", False) is not False


def enabled(pack_id: str, config_path: str | None = None) -> bool:
    """``plugins.<chave>.enabled``; ``harness`` e ``core`` sempre ligados."""
    if pack_id in ("harness", "core"):
        return True
    config = _load_config(config_path)
    if config is None:
        return True
    return packs.is_enabled(config, pack_id)


def _disabled(pack_id: str) -> tuple[bool, dict]:
    command = packs.pack_command(pack_id) or pack_id
    print(
        f"[{command}] desabilitado em harness.yaml "
        f"(plugins.{packs.config_key(pack_id)}.enabled=false)"
    )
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


def run_task(
    pack_id: str,
    config_path: str | None,
    task: str,
    params: dict | None,
    yes: bool = False,
    dry_run: bool = False,
    no_clipboard: bool = False,
) -> tuple[bool, dict]:
    """Executa uma tarefa do catálogo pelo engine (antigo ``run``)."""
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    owner = packs.owner_of(task)
    if owner and owner not in (pack_id, "core") and _forward_enabled(config_path):
        command = packs.pack_command(owner)
        print(f"[deprecado] `{task}` pertence a /{command}; encaminhando.")
        return run_task(
            owner,
            config_path,
            task,
            params,
            yes=yes,
            dry_run=dry_run,
            no_clipboard=no_clipboard,
        )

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
) -> tuple[bool, dict]:
    """Executa os blocos ``crivonansky`` de uma fonte externa."""
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    source = "file" if file else "stdin" if stdin else "clip"
    text = _read_source(source, file)
    engine = _engine(
        pack_id,
        config_path,
        yes=yes,
        dry_run=dry_run,
        no_clipboard=no_clipboard,
    )
    results, error = engine.handle_text(text, yes_allowed=False)
    if error:
        command = packs.pack_command(pack_id) or pack_id
        print(f"[{command}] {error}")
        return False, {"error": error}

    statuses = [item["status"] for item in results]
    return all(status == "success" for status in statuses), {
        "count": len(results),
        "statuses": statuses,
    }


# ---------------------------------------------------------------------------
# Relatórios
# ---------------------------------------------------------------------------
def list_tasks(pack_id: str, config_path: str | None = None) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    from .catalog import all_tasks, load_tasks

    load_tasks()
    count = 0
    for spec in all_tasks():
        if spec.pack not in (pack_id, "core"):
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
    pack_id: str, config_path: str | None, no_clipboard: bool = False
) -> tuple[bool, dict]:
    if not enabled(pack_id, config_path):
        return _disabled(pack_id)

    if pack_id == "harness":
        return run_task(pack_id, config_path, "prompt", {}, no_clipboard=no_clipboard)

    from .prompting import render

    text = render(pack_id, _load_config(config_path))
    if not no_clipboard:
        try:
            import pyperclip

            pyperclip.copy(text)
        except Exception:  # noqa: BLE001 - clipboard é best-effort
            pass
    print(text)
    return True, {"pack": pack_id}


def env_check(pack_id: str, config_path: str | None = None) -> tuple[bool, dict]:
    return run_task(pack_id, config_path, "env:check", {})
