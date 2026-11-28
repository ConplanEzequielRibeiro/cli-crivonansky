from __future__ import annotations

import base64
import shutil
import subprocess
from pathlib import Path

from core.run import cmd, series, task

ENVIRONMENT = "php5"
WORKSPACE = "sgg"
CONTAINERS = ("php-5", "db-8")
LOGS_DIR = Path(r"C:\\logs")
DB_DATA_DIR = Path(r"C:\\AmbienteDev\\db_data")
DB_DUMPS_DIR = Path(r"C:\\AmbienteDev\\www\\manipula-bases\\bases")
SGG_STORAGE_DIR = Path(r"C:\\sgg_storage")
MYSQL_DISCARDABLE_PATTERNS = ("#sql*", "*.tmp", "*.temp")


def _print(message: str, color: str | None = None) -> None:
    print(f"[{color}]{message}[/{color}]" if color else message)


def _safe(path: Path) -> bool:
    resolved = path.resolve()
    return resolved != Path(resolved.anchor) and len(resolved.parts) >= 2


def _clear(path: Path) -> None:
    if not path.exists():
        _print(f"Diretorio inexistente, ignorado: {path}", "yellow")
        return
    if not _safe(path):
        raise RuntimeError(f"Caminho recusado por seguranca: {path}")
    for item in path.iterdir():
        if item.is_dir() and not item.is_symlink():
            shutil.rmtree(item)
        else:
            item.unlink(missing_ok=True)


def _remove_patterns(path: Path, patterns: tuple[str, ...]) -> None:
    if not path.exists():
        _print(f"Diretorio inexistente, ignorado: {path}", "yellow")
        return
    if not _safe(path):
        raise RuntimeError(f"Caminho recusado por seguranca: {path}")
    files = {item for pattern in patterns for item in path.rglob(pattern) if item.is_file()}
    for item in files:
        item.unlink(missing_ok=True)
    _print(f"Temporarios removidos de {path}: {len(files)}")


def _remove_dumps() -> None:
    if not DB_DUMPS_DIR.exists():
        _print(f"Diretorio inexistente, ignorado: {DB_DUMPS_DIR}", "yellow")
        return
    dumps = [p for p in DB_DUMPS_DIR.rglob("*.sql") if p.is_file()]
    for dump in dumps:
        dump.unlink(missing_ok=True)
    _print(f"Dumps .sql removidos: {len(dumps)}")


def _ensure_containers_stopped() -> None:
    if shutil.which("docker") is None:
        raise RuntimeError("Docker nao encontrado no PATH.")
    running = []
    for name in CONTAINERS:
        result = subprocess.run(
            ["docker", "inspect", "-f", "{{.State.Running}}", name],
            capture_output=True, text=True, check=False,
        )
        if result.returncode == 0 and result.stdout.strip().lower() == "true":
            running.append(name)
    if running:
        raise RuntimeError(f"Containers ainda ativos: {', '.join(running)}")


def _powershell(script: str, elevated: bool = False, title: str = "Crivonansky") -> None:
    """Executa em uma nova janela do PowerShell e aguarda a conclusao."""
    executable = shutil.which("powershell.exe") or shutil.which("powershell")
    if not executable:
        raise RuntimeError("Windows PowerShell nao encontrado no PATH.")

    titled_script = f"$Host.UI.RawUI.WindowTitle = '{title}';\n{script}"
    encoded = base64.b64encode(titled_script.encode("utf-16-le")).decode("ascii")
    child_args = f"-NoProfile -ExecutionPolicy Bypass -EncodedCommand {encoded}"
    verb = " -Verb RunAs" if elevated else ""
    launcher = (
        f"$process = Start-Process -FilePath '{executable}'{verb} "
        f"-ArgumentList '{child_args}' -PassThru -Wait; exit $process.ExitCode"
    )
    subprocess.run(
        [executable, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", launcher],
        check=True,
        text=True,
    )



@task
def day_start():
    """Inicia o ambiente e carrega o workspace SGG."""
    return series(
        cmd(f"/environment start {ENVIRONMENT}"),
        cmd(f"/load-app --workspace {WORKSPACE}"),
    )


@task
def day_end():
    """Inicia o ambiente e carrega o workspace SGG."""
    return series(
        cmd(f"/environment stop {ENVIRONMENT}"),
        daily_cleanup
    )


@task
def daily_cleanup():
    """Limpeza leve para o fim do dia, preservando os bancos."""
    _ensure_containers_stopped()
    _clear(LOGS_DIR)
    _remove_patterns(DB_DATA_DIR, MYSQL_DISCARDABLE_PATTERNS)
    _clear(SGG_STORAGE_DIR)
    _print("Limpeza diaria concluida.", "green")


@task
def weekly_cleanup():
    """Remove bancos, dumps, logs, storage e dados Docker sem uso."""
    _ensure_containers_stopped()
    _clear(LOGS_DIR)
    _clear(DB_DATA_DIR)
    _remove_dumps()
    _clear(SGG_STORAGE_DIR)
    _powershell("docker system prune -a -f", title="Limpeza semanal do Docker")
    _print("Limpeza semanal concluida. As bases deverao ser reinstaladas.", "green")


@task
def system_maintenance():
    """Limpa temporarios e atualiza aplicativos e Windows."""
    script = r"""
$ErrorActionPreference = "Stop"
$temporaryPaths = @($env:TEMP, "$env:WINDIR\Temp") | Select-Object -Unique
foreach ($path in $temporaryPaths) {
    if (Test-Path -LiteralPath $path) {
        Get-ChildItem -LiteralPath $path -Force -ErrorAction SilentlyContinue |
            Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    }
}
winget upgrade --all --include-unknown --accept-source-agreements --accept-package-agreements
if ($LASTEXITCODE -ne 0) {
    Write-Warning "winget terminou com codigo $LASTEXITCODE."
}
if (-not (Get-Module -ListAvailable -Name PSWindowsUpdate)) {
    Install-Module PSWindowsUpdate -Scope AllUsers -Force -AllowClobber
}
Import-Module PSWindowsUpdate
Install-WindowsUpdate -AcceptAll -AutoReboot
"""
    _powershell(script, elevated=True, title="Manutencao semanal do Windows")


@task
def week_end():
    """Encerra o ambiente, limpa tudo e executa a manutencao do SO."""
    return series(day_end, weekly_cleanup, system_maintenance)


@task
def default():
    """Task padrao: inicia o ambiente de trabalho."""
    return day_start()
