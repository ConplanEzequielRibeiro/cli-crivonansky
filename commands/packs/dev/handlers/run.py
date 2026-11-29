"""``/dev run``: executa tasks do ``runfile.py``."""

from pathlib import Path

from core.run.api import get_registry
from core.run.loader import load_runfile

INIT_TEMPLATE = '''from core.run import task, src, dest, series, parallel, watch, cmd


@task
def clean():
    """Remove artefatos de build"""
    import shutil
    for d in ["dist", "build"]:
        shutil.rmtree(d, ignore_errors=True)


@task
def build():
    """Compila arquivos para dist"""
    return src("src/**/*").pipe(dest("dist"))


@task(deps=["clean"])
def rebuild():
    """Clean + build em sequencia"""
    return series(clean, build)


@task
def dev():
    """Watch mode"""
    watch("src/**/*", build)


@task
def up():
    """Sobe ambiente via CLI"""
    cmd("/docker env start dev")


@task
def down():
    """Desce ambiente via CLI"""
    cmd("/docker env stop dev")


@task
def default():
    """Task padrao (executada com /dev run run)"""
    build()
'''


def run(pack, args):
    executor = getattr(pack.context, "executor", None)

    if not args:
        return _list_tasks(executor)

    first = args[0].lower()

    if first in ("--tasks", "list"):
        return _list_tasks(executor)
    if first == "run":  # gramática antiga: /run run <task>
        return _run_task(executor, args[1] if len(args) > 1 else "default")
    if first == "watch":
        return _run_watch(executor, args[1] if len(args) > 1 else "default")
    if first == "init":
        return _init_runfile()

    return _run_task(executor, args[0])


def _list_tasks(executor):
    loaded = load_runfile(executor)
    if not loaded:
        print("[yellow]Nenhum runfile.py encontrado[/yellow]")
        print("Crie um com: /dev run init")
        return False, {"error": "runfile não encontrado"}

    registry = get_registry()
    tasks = registry.all()

    if not tasks:
        print("[yellow]Nenhuma task registrada no runfile.py[/yellow]")
        return True, {"tasks": []}

    print("[green]Tasks disponiveis:[/green]")
    for name, task_def in sorted(tasks.items()):
        desc = f" — {task_def.description}" if task_def.description else ""
        deps = f" [deps: {', '.join(task_def.deps)}]" if task_def.deps else ""
        print(f"  {name}{deps}{desc}")

    return True, {"tasks": sorted(tasks.keys())}


def _run_task(executor, task_name):
    loaded = load_runfile(executor)
    if not loaded:
        print("[red]Arquivo runfile.py nao encontrado[/red]")
        print("Crie um com: /dev run init")
        return False, {"error": "runfile não encontrado"}

    registry = get_registry()
    task_def = registry.get(task_name)

    if task_def is None:
        print(f"[red]Task '{task_name}' nao encontrada[/red]")
        print()
        _list_tasks(executor)
        return False, {"error": f"task '{task_name}' não encontrada"}

    print(f"[cyan]Executando task:[/cyan] {task_name}")
    try:
        task_def.run(registry)
        return True, {"task": task_name}
    except Exception as exc:  # noqa: BLE001 - reportar e devolver falha
        print(f"[red]Erro na task '{task_name}': {exc}[/red]")
        return False, {"task": task_name, "error": str(exc)}


def _run_watch(executor, task_name):
    loaded = load_runfile(executor)
    if not loaded:
        print("[red]Arquivo runfile.py nao encontrado[/red]")
        print("Crie um com: /dev run init")
        return False, {"error": "runfile não encontrado"}

    registry = get_registry()
    task_def = registry.get(task_name)

    if task_def is None:
        print(f"[red]Task '{task_name}' nao encontrada[/red]")
        return False, {"error": f"task '{task_name}' não encontrada"}

    print(f"[cyan]Executando task com watch:[/cyan] {task_name}")
    try:
        task_def.run(registry)
        return True, {"task": task_name, "watch": True}
    except Exception as exc:  # noqa: BLE001 - reportar e devolver falha
        print(f"[red]Erro na task '{task_name}': {exc}[/red]")
        return False, {"task": task_name, "error": str(exc)}


def _init_runfile():
    path = Path.cwd() / "runfile.py"
    if path.exists():
        print(f"[red]runfile.py ja existe em {path}[/red]")
        return False, {"error": "runfile.py já existe", "path": str(path)}

    try:
        path.write_text(INIT_TEMPLATE, encoding="utf-8")
        print(f"[green]runfile.py criado em {path}[/green]")
        return True, {"path": str(path)}
    except Exception as exc:  # noqa: BLE001 - reportar e devolver falha
        print(f"[red]Erro ao criar runfile.py: {exc}[/red]")
        return False, {"error": str(exc)}
