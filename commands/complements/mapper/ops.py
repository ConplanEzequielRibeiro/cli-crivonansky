"""Operações de ciclo de vida do plugin mapper.

Concentra instalação, preparação da base de conhecimento e diagnóstico.
Tudo fica dentro de ``commands/complements/mapper``:

* ``.venv``        - dependências Python do plugin
* ``workspace``    - mapper.yaml (ou harness.yaml legado), knowledge/ e runs/
* ``fixture``      - exemplo-locadora (RotaCar)

O módulo usa apenas a stdlib no import, para que ``/mapper install`` funcione
mesmo antes de as dependências do plugin existirem.
"""

import os
import sys
from pathlib import Path

from commands.complements.mapper_core.bootstrap import ensure_deps
from .config_template import config_path, write_default_config
from commands.complements.mapper_core.progress import Progress
from commands.complements.mapper_core.runner import run_process
from commands.complements.mapper_core.task_types import TaskResult

PLUGIN_ROOT = Path(__file__).resolve().parent
FIXTURE_ROOT = PLUGIN_ROOT / "fixture" / "exemplo-locadora"


def plugin_root() -> Path:
    return PLUGIN_ROOT


def fixture_root() -> Path:
    return FIXTURE_ROOT


def resolve_config(config_path_arg: str | None = None) -> str | None:
    if config_path_arg:
        return config_path_arg

    for name in ("MAPPER_CONFIG", "HARNESS_CONFIG"):
        env_path = os.environ.get(name)
        if env_path and os.path.isfile(env_path):
            return env_path

    try:
        from commands.complements.mapper_core.config import root_section_exists

        if root_section_exists():
            from core.packs.config import config_path as root_config_path

            return str(root_config_path())
    except Exception:  # noqa: BLE001 - config raiz é opcional
        pass

    target = config_path(PLUGIN_ROOT)
    if target.is_file():
        return str(target)

    legacy = target.with_name("harness.yaml")
    if legacy.is_file():
        return str(legacy)

    return None


def ensure_config(config_path_arg: str | None = None, force: bool = False) -> str:
    existing = resolve_config(config_path_arg)
    if existing:
        return existing

    return str(write_default_config(PLUGIN_ROOT, force=force))


def config_info(config_path_arg: str | None = None) -> dict:
    workspace = PLUGIN_ROOT / "workspace"
    info = {
        "plugin": str(PLUGIN_ROOT),
        "config": resolve_config(config_path_arg) or str(config_path(PLUGIN_ROOT)),
        "workspace": str(workspace),
        "fixture": str(FIXTURE_ROOT),
        "venv": str(PLUGIN_ROOT / ".venv"),
    }
    _add_tools_info(info, config_path_arg)
    return info


def _add_tools_info(info: dict, config_path_arg: str | None = None) -> None:
    """Mostra os tools.* resolvidos (best-effort: /mapper config roda sem PyYAML)."""
    try:
        from commands.complements.mapper_core.config import get_tool_path, load_config
    except Exception:  # noqa: BLE001 - dependências do plugin ainda não instaladas
        return

    path = resolve_config(config_path_arg)
    if not path:
        info["tools"] = "(mapper.yaml ainda não gerado)"
        return
    info["config"] = path

    try:
        # O crivonansky.json precisa do overlay local (crivonansky.local.json): com ele
        # como origem, load_config(None) aplica o merge; com o caminho explicito nao.
        from core.packs.config import config_path as root_config_path

        is_root = not config_path_arg and os.path.abspath(path) == os.path.abspath(
            str(root_config_path())
        )
        config = load_config(None if is_root else path)
    except Exception as exc:  # noqa: BLE001
        info["tools"] = f"(falha ao ler {path}: {exc})"
        return

    try:
        from types import SimpleNamespace

        from commands.complements.mapper import graphdb
        from commands.complements.mapper_core.config import get_workspace

        ctx = SimpleNamespace(config=config, workspace=get_workspace(config))
        info["graph"] = graphdb.db_path(ctx)
        info["graph_exists"] = os.path.isfile(info["graph"])
    except Exception:  # noqa: BLE001 - informativo
        pass

    for label, keys in (
        ("python", ("python",)),
        ("rg", ("rg",)),
    ):
        value = get_tool_path(config, *keys)
        info[label] = value or "(nao configurado)"
        if value and (
            os.path.isabs(value)
            or "/" in value
            or "\\" in value
            or value.lower().endswith(".exe")
        ):
            info[f"{label}_exists"] = os.path.isfile(value)

    _add_profile_info(info, config)


def _add_profile_info(info: dict, config: dict) -> None:
    """Mostra o perfil de stack efetivo e o estado do esqueleto."""
    import json

    try:
        from .profiles import resolve_profile

        profile = resolve_profile(config)
    except Exception as exc:  # noqa: BLE001
        info["stack"] = f"(falha ao resolver: {exc})"
        return

    info["stack"] = profile.name
    info["stack_label"] = profile.label
    info["db_dialect"] = profile.db_dialect
    info["encoding"] = profile.encoding
    info["extensions"] = ", ".join(sorted(profile.code_extensions)) or "(nenhuma)"
    info["sql_extensions"] = ", ".join(sorted(profile.sql_extensions)) or "(nenhuma)"

    try:
        from commands.complements.mapper_core.config import get_workspace

        workspace = get_workspace(config)
    except Exception:  # noqa: BLE001
        return

    try:
        from .filters import config_excludes

        info["exclude"] = ", ".join(config_excludes(config)) or "(nenhum)"
    except Exception:  # noqa: BLE001 - informativo
        pass

    skeleton = os.path.join(workspace, "knowledge", "skeleton", "project.json")
    if not os.path.isfile(skeleton):
        info["skeleton"] = "(nao gerado)"
        return

    try:
        with open(skeleton, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        info["skeleton"] = f"(falha ao ler: {exc})"
        return

    info["skeleton"] = (
        f"{data.get('files', 0)} arquivo(s), {data.get('symbols', 0)} símbolo(s)"
    )
    info["skeleton_stack"] = data.get("stack") or "(anterior aos perfis)"


def _set_db_env(config_path_arg: str | None) -> None:
    for name in ("MAPPER_DB_USER", "HARNESS_DB_USER"):
        os.environ.setdefault(name, "rotacar_read")
    for name in ("MAPPER_DB_PASSWORD", "HARNESS_DB_PASSWORD"):
        os.environ.setdefault(name, "readpass")
    if config_path_arg:
        os.environ["MAPPER_CONFIG"] = str(config_path_arg)
        os.environ["HARNESS_CONFIG"] = str(config_path_arg)


def _powershell(
    script: Path,
    cwd: Path | None = None,
    timeout: float = 900,
    args=(),
    stream=None,
) -> object:
    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        *args,
    ]
    return run_process(cmd, cwd=str(cwd) if cwd else None, timeout=timeout, stream=stream)


def _run_task(config_path_arg: str, task: str, params: dict | None = None) -> TaskResult:
    """Executa uma tarefa do catálogo e devolve o resultado dela."""
    if not ensure_deps():
        from commands.complements.mapper_core.bootstrap import hint

        return TaskResult(False, hint(), exit_code=2)

    from commands.complements.mapper_core.catalog import load_tasks
    from commands.complements.mapper_core.engine import MapperEngine

    load_tasks()
    engine = MapperEngine(
        config_path=config_path_arg,
        interactive=False,
        yes=True,
        sinks=["stdout"],
    )

    _text, status = engine.run(task, params or {}, yes=True)

    return TaskResult(
        success=status == "success",
        summary=f"{task}: {status}",
        details="",
        exit_code=0 if status == "success" else 1,
        status=None if status == "success" else status,
    )


# ---------------------------------------------------------------------------
# install
# ---------------------------------------------------------------------------
def install(
    force: bool = False,
    skip_docker: bool = False,
    check_only: bool = False,
    python_exe: str | None = None,
) -> TaskResult:
    script = PLUGIN_ROOT / "install.ps1"
    if not script.is_file():
        return TaskResult(False, f"instalador não encontrado: {script}", exit_code=2)

    args = ["-HostPython", sys.executable]
    if force:
        args.append("-ForceConfig")
    if skip_docker:
        args.append("-SkipDocker")
    if check_only:
        args.append("-CheckOnly")
    if python_exe:
        args.extend(["-PythonExe", str(python_exe)])

    # O install.ps1 pode demorar (clones + pip); o log fica no workspace e as
    # linhas são publicadas em tempo real (stderr na CLI, RichLog na TUI).
    progress = Progress(
        "install",
        log_path=str(PLUGIN_ROOT / "workspace" / "install.log"),
    )
    progress.start("executando install.ps1")

    result = _powershell(
        script,
        cwd=PLUGIN_ROOT,
        timeout=3600,
        args=args,
        stream=progress.log,
    )
    if getattr(result, "timed_out", False):
        progress.finish("timeout")
        return TaskResult(
            False,
            "instalação: timeout",
            details=getattr(result, "combined", ""),
            exit_code=124,
            status="timeout",
        )

    ok = result.exit_code == 0
    if ok and not check_only:
        target = write_default_config(PLUGIN_ROOT, force=force)
        details = getattr(result, "combined", "")
        details = (details + f"\nconfig: {target}").strip()
    else:
        details = getattr(result, "combined", "")

    if check_only:
        progress.finish("verificação concluída" if ok else "falha na verificação")
        summary = "dependências OK (check-only)" if ok else "falha na verificação das dependências"
    else:
        progress.finish("plugin instalado" if ok else "falha na instalação")
        summary = "plugin instalado" if ok else "falha na instalação do plugin"

    return TaskResult(
        ok,
        summary,
        details=details,
        exit_code=result.exit_code,
    )


# ---------------------------------------------------------------------------
# prepare
# ---------------------------------------------------------------------------
def prepare(
    full: bool = False,
    config_path_arg: str | None = None,
) -> TaskResult:
    config = ensure_config(config_path_arg)
    _set_db_env(config)

    # O esqueleto vem antes do db:links: é ele que resolve o símbolo
    # (função/método) de cada ocorrência de SQL.
    tasks = [
        ("db:snapshot", {}),
        ("code:skeleton", {"full": full}),
        ("db:links", {}),
    ]

    details: list[str] = []
    progress = Progress("prepare", log_path=str(PLUGIN_ROOT / "workspace" / "prepare.log"))
    progress.start(f"base de conhecimento: {len(tasks)} etapa(s)")

    for task, params in tasks:
        progress.log(f"executando {task}")
        result = _run_task(config, task, params)
        details.append(result.summary)
        if not result.success:
            progress.finish(f"interrompido em {task}")
            return TaskResult(
                False,
                f"preparação interrompida em {task}",
                details="\n".join(details),
                exit_code=result.exit_code,
                status=result.status,
            )
        progress.log(f"{task}: {result.summary}")

    progress.finish("base de conhecimento preparada")
    return TaskResult(True, "base de conhecimento preparada", details="\n".join(details))



