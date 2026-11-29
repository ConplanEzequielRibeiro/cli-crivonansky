"""``/llm send``: prompt em texto plano para a API do CapoeiraHost."""

from rich.markup import escape

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = "8765"
DEFAULT_MODEL = "gemini-pro"
DEFAULT_TIMEOUT = 180


def run(pack, args):
    parsed = pack.parse_args(args)

    prompt = parsed.get("prompt")

    if not prompt:
        print("[erro] Informe o prompt (--prompt \"<texto>\")")
        return False, {"error": "informe o prompt"}

    host = parsed.get("host", DEFAULT_HOST)
    port = str(parsed.get("port", DEFAULT_PORT))
    model = parsed.get("model", DEFAULT_MODEL)
    system = parsed.get("system")
    new_chat = parsed.get("new-chat")
    timeout = _parse_timeout(parsed.get("timeout"))

    url = f"http://{host}:{port}/api/generate"

    data = {"model": model, "prompt": prompt}
    if system:
        data["system"] = system
    if new_chat is not None:
        data["new_chat"] = (
            "false" if str(new_chat).lower() in ("false", "0", "no") else "true"
        )

    print(f"[cyan]Enviando prompt para {url}[/cyan]")

    try:
        import requests
    except ImportError as exc:
        print(
            "[erro] 'requests' ausente; instale com: "
            "pip install -r requirements-llm.txt"
        )
        return False, {"error": str(exc), "extra": "llm"}

    try:
        response = requests.post(url, data=data, timeout=timeout)
    except requests.exceptions.Timeout:
        print(f"[erro] Timeout de {timeout}s ao acessar {url}")
        return False, {"error": f"timeout ao acessar {url}", "host": host, "port": port}
    except requests.exceptions.ConnectionError:
        print(f"[erro] Nao foi possivel conectar em {url}")
        print(
            "Verifique se o CapoeiraHost esta em execucao e se a extensao esta conectada."
        )
        return False, {
            "error": f"nao foi possivel conectar em {url}",
            "host": host,
            "port": port,
        }
    except requests.exceptions.RequestException as exc:
        print(f"[erro] Erro ao acessar {url}: {exc}")
        return False, {"error": str(exc), "host": host, "port": port}

    body = response.text
    success = response.status_code == 200

    print()
    if body:
        print(escape(body))
    else:
        print("[yellow](resposta vazia)[/yellow]")

    result = {
        "host": host,
        "port": port,
        "model": model,
        "prompt": prompt,
        "status_code": response.status_code,
        "output": body,
    }

    if not success:
        print()
        print(f"[red]CapoeiraHost retornou status {response.status_code}[/red]")
        result["error"] = f"status {response.status_code}"
        return False, result

    return True, result


def _parse_timeout(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT
