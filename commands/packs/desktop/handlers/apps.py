"""``/desktop apps``: inicia aplicativos e move para o Virtual Desktop."""

import os
import shutil
import subprocess
import time
from pathlib import Path

from core.packs.config import desktop_apps, desktop_workspaces
from core.packs.helpers.proc import run_capture

PACK_ROOT = Path(__file__).resolve().parents[1]
COMMANDS_ROOT = PACK_ROOT.parents[1]

PACK_EXE = PACK_ROOT / "bin" / "VirtualDesktop11.exe"
LEGACY_EXE = COMMANDS_ROOT / "complements" / "load_app_plugin" / "VirtualDesktop11.exe"


def run(pack, args):
    parsed = _parse_args(args)
    workspace = parsed.get("workspace")

    if workspace:
        if isinstance(workspace, str):
            return _run_workspace(workspace)
        print("Use --workspace <nome> para carregar um workspace")
        return False, {"error": "--workspace requer um nome"}

    app = parsed.get("app")
    desktop = parsed.get("desktop")
    params = parsed.get("params", "")

    if not app:
        print(
            "Favor informar o app a ser iniciado, o caminho para o executável, "
            "ou use --workspace <nome>"
        )
        return False, {"error": "app não informado"}

    ok = _launch_and_move(app, desktop, params)
    return ok, {"app": app} if ok else {"app": app, "error": "falha ao iniciar"}


def _launch_and_move(app_name, desktop=None, params_str=""):
    app_command = _resolve_app_command(app_name)
    if not app_command:
        print(f"  [SKIP] '{app_name}' não localizado")
        return False

    try:
        _spawn_app(app_command, params_str)

        if desktop is not None and desktop != "":
            try:
                desktop_int = int(desktop)
            except ValueError:
                print(f"  desktop inválido para '{app_name}', ignorando")
                return True

            _move_to_desktop(app_name, desktop_int)

        return True
    except Exception as exc:  # noqa: BLE001 - reportar e devolver falha
        print(f"  [ERRO] '{app_name}': {exc}")
        return False


def _move_to_desktop(app_term, desktop_int):
    exe_path = _virtual_desktop_path()

    pid = _get_window_pid(app_term, timeout=5)
    if pid and _move_window(exe_path, desktop_int, pid):
        return

    pid = _get_window_pid_fallback(app_term, timeout=6)
    if pid and _move_window(exe_path, desktop_int, pid):
        return

    _move_active_window(exe_path, desktop_int)


def _run_workspace(workspace_name):
    workspaces = desktop_workspaces()

    if workspace_name not in workspaces:
        print(f"Workspace '{workspace_name}' não encontrado")
        _list_workspaces(workspaces)
        return False, {"error": f"workspace '{workspace_name}' não encontrado"}

    apps = workspaces[workspace_name].get("apps", [])
    if not apps:
        print(f"Workspace '{workspace_name}' não possui aplicações")
        return False, {"error": f"workspace '{workspace_name}' sem aplicações"}

    print(f"Carregando workspace '{workspace_name}'...\n")
    launched = []
    failed = []
    for entry in apps:
        app_name = entry.get("app")
        if not app_name:
            print("  [SKIP] entrada sem 'app'")
            failed.append("<sem app>")
            continue

        desktop = entry.get("desktop")
        entry_params = entry.get("params", "")

        print(f"  Iniciando '{app_name}'...")
        if _launch_and_move(app_name, desktop, entry_params):
            launched.append(app_name)
        else:
            failed.append(app_name)
        time.sleep(0.5)

    print(f"\nWorkspace '{workspace_name}' carregado")

    return (len(failed) == 0), {
        "workspace": workspace_name,
        "launched": launched,
        "failed": failed,
    }


def _list_workspaces(workspaces):
    if not workspaces:
        print(
            "Nenhum workspace disponível "
            "(crivonansky.json#desktop.workspaces não encontrado ou vazio)"
        )
        return

    print("Workspaces disponíveis:")
    for name in workspaces:
        apps = workspaces[name].get("apps", [])
        print(f"  - {name} ({len(apps)} aplicações)")


def _get_window_pid(app, timeout=5):
    start = time.time()
    term = app.lower().replace(".exe", "")
    while time.time() - start < timeout:
        try:
            result = run_capture(
                [
                    "powershell",
                    "-Command",
                    f"""
                        Get-Process |
                        Where-Object {{
                            $_.MainWindowHandle -ne 0 -and
                            $_.ProcessName -like '*{term}*'
                        }} |
                        Sort-Object StartTime -Descending |
                        Select-Object -First 1 -ExpandProperty Id
                        """,
                ]
            )
            pid = result.stdout.strip()
            if pid.isdigit():
                return pid
        except Exception:  # noqa: BLE001 - tenta de novo até o timeout
            pass
        time.sleep(0.3)
    return None


def _get_window_pid_fallback(app, timeout=6):
    start = time.time()
    term = app.lower().replace(".exe", "")
    while time.time() - start < timeout:
        try:
            result = run_capture(
                [
                    "powershell",
                    "-Command",
                    f"""
                        Get-Process |
                        Where-Object {{
                            $_.MainWindowHandle -ne 0 -and
                            (
                                $_.ProcessName -like '*{term}*' -or
                                $_.MainWindowTitle -like '*{term}*'
                            )
                        }} |
                        Sort-Object StartTime -Descending |
                        Select-Object -First 1 -ExpandProperty Id
                        """,
                ]
            )
            pid = result.stdout.strip()
            if pid.isdigit():
                return pid
        except Exception:  # noqa: BLE001 - tenta de novo até o timeout
            pass
        time.sleep(0.4)
    return None


def _move_window(exe_path, desktop, pid):
    try:
        subprocess.Popen(
            [exe_path, f"/gd:{desktop}", f"/mw:{pid}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except Exception:  # noqa: BLE001 - binário ausente
        return False


def _move_active_window(exe_path, desktop):
    time.sleep(2)
    for _ in range(4):
        try:
            subprocess.Popen(
                [exe_path, f"/gd:{desktop}", "/ma"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as exc:  # noqa: BLE001 - binário ausente
            print(f"erro ao mover janela ativa: {exc}")
        time.sleep(0.5)


def _virtual_desktop_path():
    for candidate in (PACK_EXE, LEGACY_EXE):
        if candidate.exists():
            return str(candidate)
    return str(PACK_EXE)


def _resolve_app_command(app):
    if os.path.isfile(app):
        return os.path.abspath(app)

    resolved = shutil.which(app)
    if resolved:
        return resolved

    configured = desktop_apps().get(app)
    if isinstance(configured, str):
        return configured
    if isinstance(configured, list) and configured:
        return configured

    return None


def _as_command_list(app_command):
    if isinstance(app_command, str):
        return [app_command]
    return list(app_command)


def _needs_cmd_wrapper(app_command):
    command = _as_command_list(app_command)
    if not command:
        return False
    ext = os.path.splitext(command[0])[1].lower()
    return ext in (".cmd", ".bat")


def _decode_params_block(value):
    """Decodifica apenas: ``\\\\`` -> ``\\`` e ``\\"`` -> ``"``."""
    if value is None:
        return ""

    text = str(value)
    result = []
    i = 0

    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt == "\\":
                result.append("\\")
                i += 2
                continue
            if nxt == '"':
                result.append('"')
                i += 2
                continue
        result.append(ch)
        i += 1

    return "".join(result).strip()


def _build_command_line(app_command, raw_params=""):
    base_parts = _as_command_list(app_command)
    base_cmd = subprocess.list2cmdline(base_parts)

    raw_params = (raw_params or "").strip()
    if raw_params:
        return f"{base_cmd} {raw_params}"
    return base_cmd


def _spawn_app(app_command, params_str=""):
    raw_params = ""
    if isinstance(params_str, str) and params_str.strip():
        raw_params = _decode_params_block(params_str)

    if raw_params:
        full_command = _build_command_line(app_command, raw_params)
        return subprocess.Popen(full_command, shell=True)

    command = _as_command_list(app_command)
    if _needs_cmd_wrapper(command):
        command = ["cmd", "/c", *command]

    return subprocess.Popen(command)


def _parse_args(args):
    """Igual ao parse genérico, mas aceita o app como primeiro posicional."""
    result = {}
    positional = []
    i = 0

    while i < len(args):
        if args[i].startswith("--"):
            key = args[i][2:]
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                result[key] = args[i + 1]
                i += 2
            else:
                result[key] = True
                i += 1
        else:
            positional.append(args[i])
            i += 1

    if "app" not in result and positional:
        result["app"] = positional[0]

    return result
