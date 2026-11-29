"""``/docker logs``: últimas linhas de log de um container."""

from rich.markup import escape

from core.packs.helpers.proc import combine_output, docker_state, run_capture

DEFAULT_LINES = 100


def run(pack, args):
    if not args:
        print("[erro] Informe o container (/docker logs <container> [--lines N])")
        return False, {"error": "informe o container"}

    container = args[0]
    parsed = pack.parse_args(args[1:])
    lines = _parse_lines(parsed.get("lines"))

    state, error = docker_state(container)
    if error:
        print(f"[erro] {error}")
        return False, {"error": error, "container": container}

    try:
        result = run_capture(["docker", "logs", "--tail", str(lines), container])
    except Exception as exc:  # noqa: BLE001 - docker indisponível
        print(f"[erro] Falha ao ler os logs: {exc}")
        return False, {"error": str(exc), "container": container}

    output = combine_output(result)

    print(f"[cyan]$ docker logs --tail {lines} {escape(container)}[/cyan]")
    if output:
        print(escape(output))
    else:
        print("[yellow](sem saída)[/yellow]")

    return result.returncode == 0, {
        "container": container,
        "lines": lines,
        "returncode": result.returncode,
        "output": output,
    }


def _parse_lines(value) -> int:
    try:
        lines = int(value)
    except (TypeError, ValueError):
        return DEFAULT_LINES
    return lines if lines > 0 else DEFAULT_LINES
