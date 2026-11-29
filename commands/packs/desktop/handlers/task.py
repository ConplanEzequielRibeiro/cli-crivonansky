"""``/desktop task``: controle de tarefas em uma nova janela."""

from commands.complements.task_plugin.domain import TaskState
from commands.complements.task_plugin.services import TaskService
from core.packs.helpers.proc import ps_launch


def run(pack, args):
    if (
        not args
        or (args[0] not in ["start", "resume", "report", "list"])
        or (args[0] != "list" and len(args) < 2)
    ):
        print("Uso: task <start|resume|report|list> <codigo>")
        return False, {"error": "uso incompleto"}

    if args[0] == "list":
        service = TaskService()
        tasks = service.list_all()

        if not tasks:
            print("Nenhuma task cadastrada.")
            return True, {"tasks": []}

        print("📋 TASKS CADASTRADAS\n")
        for task in tasks:
            status = _format_status(task["status"])
            print(f"  • {task['codigo']}    {status}    {_fmt(task['total'])}")

        return True, {"tasks": tasks}

    if args[0] == "report":
        codigo = args[1] if len(args) > 1 else None
        if not codigo:
            print("Informe o código da task")
            return False, {"error": "código não informado"}
        service = TaskService()

        report = service.report(codigo)
        _print_report(report)
        return True, {"report": report}

    # Monta comando da tool
    cmd = ["py -m ", "commands.complements.task_plugin.cli"] + args

    # Monta comando PowerShell
    ps_command = (
        f"(Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; "
        f"(& .venv\\Scripts\\Activate.ps1);" + " ".join(cmd)
    )

    # Abre nova janela do PowerShell
    if not ps_launch(ps_command, width=70, height=20):
        return False, {"error": "falha ao abrir o PowerShell"}
    print("Task iniciada em nova janela.")
    return True, {"action": args[0], "code": args[1], "opened": True}


def _fmt(td):
    s = int(td.total_seconds())
    return f"{s//3600:02}:{(s%3600)//60:02}:{s%60:02}"


def _format_status(state):
    if state == TaskState.RUNNING:
        return "▶ running"
    if state == TaskState.PAUSED:
        return "⏸ paused"
    if state == TaskState.FINISHED:
        return "✔ finished"
    return "○ idle"


def _print_report(report):
    def fmt(td):
        s = int(td.total_seconds())
        return f"{s//3600:02}:{(s%3600)//60:02}:{s%60:02}"

    print("\n📊 RELATÓRIO\n")

    print(f"⏱ Total: {fmt(report['total_time'])}")
    print(f"📦 Sessões: {report['session_count']}")
    print(f"⏸ Pausas: {report['pause_count']}")

    print("\n📈 Sessões:")
    for index, session in enumerate(report["sessions"], 1):
        print(f"  {index}. {fmt(session)}")

    print("\n📝 Pausas:")
    for pause in report["pauses"]:
        print(f"  - {pause['at']} → {pause.get('note','')}")
