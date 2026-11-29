"""``/docker exec``: executa um comando dentro de um container Linux."""

from rich.markup import escape

from core.packs.helpers.proc import combine_output, docker_exec, docker_state


def run(pack, args):
    parsed = pack.parse_args(args)

    container = parsed.get("container")
    command = parsed.get("command")

    if not container:
        print("[erro] Informe o container (--container <container>)")
        return False, {"error": "informe o container"}

    if not command:
        print("[erro] Informe o comando (--command \"<comando>\")")
        return False, {"error": "informe o comando"}

    state, error = docker_state(container)

    if error:
        print(f"[erro] {error}")
        return False, {"error": error, "container": container}

    if state != "true":
        message = f"container '{container}' nao esta em execucao"
        print(f"[erro] {message}")
        return False, {"error": message, "container": container}

    try:
        result = docker_exec(container, command)
    except Exception as exc:  # noqa: BLE001 - docker indisponível
        print(f"[erro] Falha ao executar no container: {exc}")
        return False, {"error": str(exc), "container": container}

    output = combine_output(result)

    print(f"[cyan]$ docker exec {escape(container)} sh -c \"{escape(command)}\"[/cyan]")
    if output:
        print(escape(output))
    else:
        print(f"[yellow](sem saida) exit code {result.returncode}[/yellow]")

    return result.returncode == 0, {
        "container": container,
        "command": command,
        "returncode": result.returncode,
        "output": output,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
