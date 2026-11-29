import subprocess
from pathlib import Path

from core.run import task, series


SCRIPT_DIR = Path(__file__).resolve().parent / "scripts" / "maintenance"
FIXTURE_DIR = (
    Path(__file__).resolve().parent
    / "commands"
    / "complements"
    / "harness"
    / "fixture"
    / "exemplo-locadora"
)


def _run_elevated(script_name: str):
    script = SCRIPT_DIR / script_name
    inner = (
        f"Start-Process powershell -Verb RunAs "
        f"-ArgumentList '-ExecutionPolicy','Bypass','-File','{script}'"
    )
    subprocess.Popen(f'start powershell -NoExit -Command "{inner}"', shell=True)


@task
def fixture_setup():
    """Sobe a fixture MySQL/PHP do exemplo e cria os usuarios de leitura"""
    script = FIXTURE_DIR / "setup.ps1"
    if not script.is_file():
        raise FileNotFoundError(f"fixture nao encontrada: {script}")
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
        ],
        cwd=FIXTURE_DIR,
        check=True,
    )


@task
def sync_clock():
    """Sincroniza o relogio do sistema (W32Time)"""
    _run_elevated("sync_clock.ps1")


@task
def update_apps():
    """Atualiza os aplicativos do computador via winget"""
    _run_elevated("update_apps.ps1")


@task
def clean_temp():
    """Remove arquivos temporarios e esvazia a lixeira"""
    _run_elevated("clean_temp.ps1")


@task
def cleanup_weekly():
    """Limpeza semanal de arquivos temporarios do sistema"""
    _run_elevated("clean_temp_weekly.ps1")


@task
def maintenance():
    """Manutencao do computador (relogio, aplicativos e limpeza)"""
    return series("sync_clock", "update_apps", "clean_temp")


@task
def default():
    """Task padrao (executada com /run run)"""
    maintenance()


# Tarefas do ambiente local (arquivo nao versionado; veja .gitignore).
# O arquivo pode importar de core.run e sobrescrever tasks deste runfile.
_LOCAL_RUNFILE = Path(__file__).with_name("runfile.local.py")
if _LOCAL_RUNFILE.exists():
    try:
        _local_source = _LOCAL_RUNFILE.read_text(encoding="utf-8-sig")
        exec(compile(_local_source, str(_LOCAL_RUNFILE), "exec"), globals())
    except Exception as exc:  # noqa: BLE001 - o runfile principal continua valido
        print(f"runfile.local.py: {exc}")
