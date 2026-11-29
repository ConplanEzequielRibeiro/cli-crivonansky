"""``/db tools``: otimização e instalação de dumps MySQL."""

import os
import shutil
from pathlib import Path

from core.packs.helpers.proc import ps_launch

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # commands/


def run(pack, args):
    print("Executando db tools")

    parsed_args = pack.parse_args(args)

    if not parsed_args:
        print("[INFO] Nenhuma ação especificada.")
        return False, {"error": "nenhuma ação especificada"}

    if "optimize" in parsed_args:
        return _handle_optimize(parsed_args["optimize"])

    if "install" in parsed_args:
        return _handle_install(parsed_args)

    print("[ERRO] Ação inválida.")
    return False, {"error": "ação inválida"}


def _handle_optimize(dump_path: str):
    if not os.path.exists(dump_path):
        print(f"[ERRO] Arquivo não encontrado: {dump_path}")
        return False, {"error": f"arquivo não encontrado: {dump_path}"}

    command = (
        f'py -m commands.complements.db_tools_plugin.dump_insert_optimizer '
        f'--input_file "{dump_path}"'
    )

    if not _run_in_powershell(command):
        return False, {"error": "falha ao abrir o PowerShell"}

    return True, {"action": "optimize", "dump": dump_path, "command": command}


def _handle_install(args: dict):
    dump_path = args.get("install")

    if not dump_path or not os.path.exists(dump_path):
        print(f"[ERRO] Arquivo não encontrado: {dump_path}")
        return False, {"error": f"arquivo não encontrado: {dump_path}"}

    mysql_bin = _resolve_mysql_binary()
    if not mysql_bin:
        print("[ERRO] mysql não encontrado.")
        return False, {"error": "mysql não encontrado"}

    host = args.get("host", "localhost")
    user = args.get("user", "root")
    password = args.get("password", "")
    database = args.get("database")
    port = args.get("port")

    if not database:
        print("[ERRO] --database é obrigatório")
        return False, {"error": "--database é obrigatório"}

    port_part = f"-P {port}" if port else ""
    password_part = f"-p{password}" if password else "-p"

    command = (
        f'"{mysql_bin}" '
        f"-h {host} {port_part} "
        f"-u {user} {password_part} "
        f'{database} < "{dump_path}"'
    )

    if not _run_in_powershell(command):
        return False, {"error": "falha ao abrir o PowerShell"}

    return True, {
        "action": "install",
        "dump": dump_path,
        "database": database,
        "command": command,
    }


def _run_in_powershell(command: str, no_exit: bool = False):
    activation = "(& .venv\\Scripts\\Activate.ps1); "
    inner = (
        "(Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; "
        f"{activation}{command}"
    )
    return ps_launch(inner, no_exit=no_exit)


def _resolve_mysql_binary():
    local_path = os.path.join(
        str(PROJECT_ROOT), "bin", "mysql", "bin", "mysql.exe"
    )

    if os.path.exists(local_path):
        return local_path

    mysql_path = shutil.which("mysql")
    if mysql_path:
        return mysql_path

    return None
