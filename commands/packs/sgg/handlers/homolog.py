"""``/sgg homolog``: cria ou remove ambientes temporários de homologação do SGG."""

from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess

from commands.packs.sgg.config import sgg_root, www_root

LOGIN_PATCH_MARKER = 'if (!$result["success"] || !$result){'


def run(pack, parsed):
    env_name = parsed["env"]
    if not env_name or any(sep in env_name for sep in ("/", "\\", "..")):
        print(f"[red]Nome de ambiente inválido: {env_name}[/red]")
        return False, {"error": f"nome de ambiente inválido: {env_name}"}

    target_path = os.path.join(www_root(), env_name)
    if parsed.action == "create":
        return _create_env(env_name, target_path)
    return _destroy_env(env_name, target_path)


def _create_env(env_name, target_path):
    if os.path.exists(target_path):
        print(f"[yellow]Ambiente já existe: {target_path}[/yellow]")
        return False, {"error": "ambiente já existe", "path": target_path}

    base_path = sgg_root()
    if not os.path.isdir(base_path):
        print(f"[red]Raiz do SGG não encontrada: {base_path}[/red]")
        return False, {"error": "raiz do SGG não encontrada", "path": base_path}

    print("[yellow]Copiando ambiente base...[/yellow]")
    shutil.copytree(base_path, target_path, ignore=shutil.ignore_patterns(".git"))
    print(f"[green]Ambiente criado em: {target_path}[/green]")

    _patch_php_files(target_path)

    url = f"http://{_host_ip()}/{env_name}/admin/"
    print("[green]Ambiente disponível em:[/green]")
    print(f"[cyan]{url}[/cyan]")

    _copy_to_clipboard(url)
    _open_in_browser(url)
    return True, {"path": target_path, "url": url}


def _destroy_env(env_name, target_path):
    if not os.path.exists(target_path):
        print(f"[yellow]Ambiente não encontrado: {target_path}[/yellow]")
        return False, {"error": "ambiente não encontrado", "path": target_path}

    shutil.rmtree(target_path)
    print(f"[green]Ambiente removido: {env_name}[/green]")
    return True, {"path": target_path}


def _patch_php_files(target_path):
    file1 = os.path.join(target_path, "include", "confere_ips_paineis_admin.php")
    if os.path.exists(file1):
        print("[yellow]Patch confere_ips_paineis_admin...[/yellow]")
        content = (
            "<?php\n"
            "function confere_ips_paineis_admin(){\n"
            "    return;\n"
            "}\n"
        )
        _, encoding = _read_file_safe(file1)
        with open(file1, "w", encoding=encoding) as handle:
            handle.write(content)

    file2 = os.path.join(target_path, "include", "login_usuario.php")
    if os.path.exists(file2):
        print("[yellow]Patch login_usuario...[/yellow]")
        lines, encoding = _read_file_safe(file2)

        new_lines = []
        inside_block = False
        for line in lines:
            if LOGIN_PATCH_MARKER in line:
                inside_block = True
                continue
            if inside_block and "}" in line:
                inside_block = False
                continue
            if not inside_block:
                new_lines.append(line)

        with open(file2, "w", encoding=encoding) as handle:
            handle.writelines(new_lines)


def _read_file_safe(path):
    """Lê em UTF-8 com fallback para latin-1. Devolve (linhas, encoding)."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.readlines(), "utf-8"
    except UnicodeDecodeError:
        with open(path, "r", encoding="latin-1") as handle:
            return handle.readlines(), "latin-1"


def _host_ip():
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip.startswith("127.") or ip == "localhost":
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            probe.connect(("8.8.8.8", 80))
            ip = probe.getsockname()[0]
            probe.close()
        return ip
    except Exception:
        return "IP_NAO_ENCONTRADO"


def _copy_to_clipboard(text):
    try:
        system = platform.system()
        if system == "Windows":
            subprocess.run("clip", input=text, text=True, check=True)
        elif system == "Linux":
            subprocess.run(
                ["xclip", "-selection", "clipboard"], input=text, text=True, check=True
            )
        elif system == "Darwin":
            subprocess.run("pbcopy", input=text, text=True, check=True)
        print("[green]URL copiada para o clipboard[/green]")
    except Exception as exc:
        print(f"[red]Falha ao copiar para o clipboard: {exc}[/red]")


def _open_in_browser(url):
    try:
        system = platform.system()
        if system == "Windows":
            subprocess.run(["start", url], shell=True)
        elif system == "Linux":
            subprocess.run(["xdg-open", url])
        elif system == "Darwin":
            subprocess.run(["open", url])
        print("[green]Abrindo no navegador...[/green]")
    except Exception as exc:
        print(f"[yellow]Não foi possível abrir o navegador: {exc}[/yellow]")
