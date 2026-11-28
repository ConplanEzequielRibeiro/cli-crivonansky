"""Tarefas cli:run e cli:list: comandos da CLI sob a política do harness."""

import json
import os
import threading

from commands.complements.harness_core.catalog import register
from commands.complements.harness_core.contract import RESULT_RE
from commands.complements.harness_core.formatter import mask_secrets
from commands.complements.harness_core.task_types import TaskResult, TaskSpec
from commands.complements.harness_core.util import as_bool

from ..classify import classify, cli_settings, describe

# Chaves de ``dados`` que apontam para arquivos gerados pelo comando.
ARTIFACT_KEYS = ("file", "path", "output", "zip")

# Cerca de código dentro de ``details`` fecharia o bloco crivonansky-result.
_FENCE = "```"
_FENCE_SAFE = "'''"


def build_executor():
    """Executor novo a cada chamada (isola ``last_result``, como a API REST)."""
    from core.bootstrap import build_executor as _build

    return _build()


def _parse(line: str) -> tuple[str | None, list[str], str]:
    """(nome, argumentos, erro) com o mesmo parser da TUI."""
    from core.parser import CommandParser

    try:
        name, args = CommandParser.parse(line)
    except ValueError as exc:
        return None, [], f"linha de comando inválida: {exc}"
    if not name or not str(name).startswith("/"):
        return None, [], "'command' deve iniciar com '/' (ex.: /help)"
    return str(name), list(args), ""


def intent_for(params: dict, config: dict) -> str:
    """Só pede confirmação quando o comando pode mesmo executar.

    Os casos que terminam em recusa (``denied``, ``destructive`` sem
    ``allow_destructive``, linha inválida) não passam por um y/N inútil: o
    handler os recusa com o mesmo critério.
    """
    name, args, error = _parse(str(params.get("command") or "").strip())
    if error:
        return "read"
    kind = classify(name, args, config)
    if kind.intent == "write":
        return "write"
    if kind.intent == "destructive" and as_bool(params.get("allow_destructive")):
        return "write"
    return "read"


def preview(ctx, params: dict) -> str | None:
    line = str(params.get("command") or "").strip()
    name, args, error = _parse(line)
    if error:
        return None
    kind = classify(name, args, ctx.config)
    lines = [
        f"comando: {mask_secrets(line, ctx.config)}",
        f"classificação: {kind.intent} ({kind.source})",
    ]
    if kind.reason:
        lines.append(f"motivo: {kind.reason}")
    return "\n".join(lines)


def _timeout(value, settings: dict) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return settings["timeout"]
    if number <= 0:
        return settings["timeout"]
    return min(number, settings["max_timeout"])


def _unwrap(output: str) -> tuple[str | None, str]:
    """Desembrulha um ``crivonansky-result`` impresso pelo comando (ex.: ``/help``).

    Devolve ``(summary, details)``; sem bloco, ``(None, output)``.
    """
    match = RESULT_RE.search(output)
    if not match:
        return None, output

    import yaml

    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return None, output
    if not isinstance(data, dict):
        return None, output

    summary = data.get("summary")
    inner = str(data.get("details") or "").rstrip()
    rest = (output[: match.start()] + output[match.end():]).strip()
    details = "\n\n".join(part for part in (rest, inner) if part)
    return (str(summary) if summary else None), details


def _artifacts(data) -> list[str]:
    found: list[str] = []
    if isinstance(data, dict):
        for key in ARTIFACT_KEYS:
            value = data.get(key)
            if isinstance(value, str) and os.path.isfile(value):
                full = os.path.abspath(value)
                if full not in found:
                    found.append(full)
    return found


def handle_run(ctx, params: dict) -> TaskResult:
    settings = cli_settings(ctx.config)
    line = str(params.get("command") or "").strip()

    name, args, error = _parse(line)
    if error:
        return TaskResult(False, error, exit_code=2, status="error")

    kind = classify(name, args, ctx.config)
    if kind.intent == "denied":
        return TaskResult(
            False, f"{name}: negado", details=kind.reason, exit_code=3, status="denied"
        )
    if kind.intent == "destructive" and not as_bool(params.get("allow_destructive")):
        return TaskResult(
            False,
            f"{name}: comando destrutivo",
            details=(
                f"{kind.reason}. Para executar, repita o bloco com "
                "`allow_destructive: true` (e confirme)."
            ),
            exit_code=3,
            status="denied",
        )

    executor = build_executor()
    if executor.registry.get(name) is None:
        return TaskResult(
            False, f"comando não encontrado: {name}", exit_code=2, status="error"
        )

    timeout = _timeout(params.get("timeout"), settings)
    box: dict = {}

    def work():
        try:
            box["output"] = executor.execute(line)
        except Exception as exc:  # noqa: BLE001 - o executor já captura; defesa extra
            box["error"] = exc

    worker = threading.Thread(target=work, name="harness-cli-run", daemon=True)
    worker.start()
    worker.join(timeout)
    if worker.is_alive():
        return TaskResult(
            False,
            f"{name}: timeout após {timeout:g}s",
            details="O comando não foi interrompido e termina em segundo plano.",
            exit_code=124,
            status="timeout",
        )
    if "error" in box:
        return TaskResult(False, f"{name} falhou: {box['error']}", exit_code=1)

    try:
        success, data = executor.last_result
    except (TypeError, ValueError):
        success, data = True, None

    from core.output import strip_markup

    nested_summary, text = _unwrap(strip_markup(box.get("output") or ""))
    text = text.replace(_FENCE, _FENCE_SAFE).strip()

    data_status = data.get("status") if isinstance(data, dict) else None
    failed_by_data = (
        data_status is not None and str(data_status) in settings["failure_data_status"]
    )
    ok = bool(success) and not failed_by_data

    parts = [text]
    if data:
        dumped = json.dumps(data, ensure_ascii=False, indent=2, default=str)
        parts.append("dados:\n" + dumped.replace(_FENCE, _FENCE_SAFE))
    details = "\n\n".join(part for part in parts if part)

    if ok:
        summary = nested_summary or f"{name} concluído"
    elif failed_by_data:
        summary = f"{name} falhou (status={data_status})"
    else:
        reason = data.get("error") if isinstance(data, dict) else None
        summary = f"{name} falhou: {reason}" if reason else f"{name} falhou"

    return TaskResult(
        ok,
        summary,
        details=details,
        artifacts=_artifacts(data),
        exit_code=0 if ok else 1,
        hint="use as opções do próprio comando para reduzir a saída",
    )


def handle_list(ctx, params: dict) -> TaskResult:
    executor = build_executor()
    needle = str(params.get("filter") or "").strip().lower()

    rows = []
    for name in sorted(executor.registry.all()):
        if needle and needle not in name.lower():
            continue
        label, note = describe(name, ctx.config)
        description = getattr(executor.registry.get(name), "description", "") or ""
        # Colchetes seriam lidos como marcação Rich e sumiriam na tela.
        row = f"{name:<26} ({label}) {description}".rstrip()
        if note:
            row += f" — {note}"
        rows.append(row)

    return TaskResult(
        True,
        f"{len(rows)} comando(s)",
        details="\n".join(rows),
        hint="use `filter` para restringir por nome",
    )


def prompt_text(config: dict) -> str:
    """Parágrafo do prompt do pack: o que pode ser pedido por ``cli:run``."""
    executor = build_executor()
    lines = []
    for name in sorted(executor.registry.all()):
        label, _note = describe(name, config)
        if label.split(";", 1)[0] == "denied":
            continue
        lines.append(f"- `{name}` ({label})")

    listed = "\n".join(lines) or "- (nenhum comando disponível)"
    return (
        "\nComandos da CLI que `cli:run` executa (classificação entre parênteses):\n"
        f"{listed}\n\n"
        "`read` roda direto; `write` pede confirmação do usuário; `destructive` exige "
        "`allow_destructive: true` no bloco, além da confirmação. Comandos `/harness*` "
        "e interativos não rodam por `cli:run`. Peça `cli:list` para ver a lista atual.\n"
        "\nExemplo:\n\n"
        "```crivonansky\n"
        "harness: 1\n"
        "task: cli:run\n"
        "params: { command: '/help' }\n"
        "```\n"
    )


register(
    TaskSpec(
        name="cli:run", pack="harness_cli",
        intent="write",
        description="Executa um comando da CLI do Crivonansky (classificado, com confirmação e redact)",
        required=["command"],
        optional=["timeout", "allow_destructive"],
        handler=handle_run,
        intent_fn=intent_for,
        preview_fn=preview,
    )
)

register(
    TaskSpec(
        name="cli:list", pack="harness_cli",
        intent="read",
        description="Lista os comandos da CLI e a classificação de cada um",
        required=[],
        optional=["filter"],
        handler=handle_list,
    )
)
