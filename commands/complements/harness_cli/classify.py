"""Classificação dos comandos da CLI para a tarefa ``cli:run``.

Funções puras: não importam handlers nem o registro de comandos. A ordem de
resolução (a primeira que casar vence) é:

1. bloqueio fixo (``/harness``, ``/harness-*`` e ``/docker shell``), que
   nenhuma configuração libera;
2. ``cli.commands`` do ``harness.yaml``;
3. padrões embutidos (somente comandos versionados no repositório);
4. ``cli.default_intent`` (padrão ``write``; nunca ``read``).
"""

from dataclasses import dataclass

INTENTS = ("read", "write", "destructive", "denied")

DEFAULT_TIMEOUT = 120.0
DEFAULT_MAX_TIMEOUT = 600.0

_RULE_KEYS = (
    ("denied_when", "denied"),
    ("destructive_when", "destructive"),
    ("read_when", "read"),
)

_RELEASE_HINT = "negado por padrão; libere em cli.commands do harness.yaml"

# Classificações embutidas. Comandos privados de cada instalação entram só pelo
# ``harness.yaml`` (cli.commands), nunca aqui.
BUILTIN = {
    "/help": {"default": "read"},
    "/docker": {
        "default": "write",
        "read_when": ["env list", "logs"],
    },
    "/db": {"default": "write", "destructive_when": ["--install"]},
    "/web": {
        "default": "read",
        "denied_when": ["capture"],
        "reason": f"sessão de navegador interativa; {_RELEASE_HINT}",
    },
    "/dev": {
        "default": "write",
        "read_when": ["run list", "--tasks"],
        "denied_when": ["run watch"],
        "reason": "`watch` bloqueia até ser interrompido",
    },
    "/desktop": {
        "default": "denied",
        "read_when": ["metrics"],
        "reason": f"abre janelas na área de trabalho; {_RELEASE_HINT}",
    },
    "/llm": {
        "default": "denied",
        "reason": f"envia o conteúdo a outro LLM; {_RELEASE_HINT}",
    },
}


@dataclass(frozen=True)
class Classification:
    intent: str  # read | write | destructive | denied
    reason: str = ""
    source: str = ""  # bloqueio fixo | harness.yaml | padrão


def _norm(name: str) -> str:
    return "/" + str(name or "").strip().lstrip("/").lower()


def _fixed_denial(key: str, args: list[str] | None = None) -> str | None:
    if key == "/harness" or key.startswith("/harness-"):
        return (
            "comando do harness: use o bloco da tarefa correspondente "
            "(cli:run não contorna a política)"
        )
    lowered = [str(arg).lower() for arg in (args or [])]
    if key == "/docker" and lowered[:1] == ["shell"]:
        return "terminal interativo: só o usuário"
    return None


def _num(value, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if number > 0 else default


def cli_settings(config: dict) -> dict:
    """Valores efetivos de ``cli.*`` (única leitura da seção, com os padrões)."""
    node = (config or {}).get("cli")
    node = node if isinstance(node, dict) else {}

    timeout = _num(node.get("timeout"), DEFAULT_TIMEOUT)
    max_timeout = _num(node.get("max_timeout"), DEFAULT_MAX_TIMEOUT)

    default_intent = str(node.get("default_intent") or "write").strip().lower()
    if default_intent not in ("write", "destructive", "denied"):
        default_intent = "write"  # comando desconhecido nunca é leitura

    statuses = node.get("failure_data_status") or []
    if isinstance(statuses, str):
        statuses = [statuses]

    commands = node.get("commands")
    return {
        "timeout": min(timeout, max_timeout),
        "max_timeout": max_timeout,
        "default_intent": default_intent,
        "failure_data_status": [str(item) for item in statuses],
        "local_commands": len(commands) if isinstance(commands, dict) else 0,
    }


def _tokens(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    return []


def _matches(tokens: list[str], args: list[str]) -> bool:
    """Token = subcomando (``env``), par de subcomandos (``env list``) ou flag.

    Com packs, o primeiro argumento é o subcomando e o verbo vem depois; por isso
    o par ``"<sub> <verbo>"`` também é comparado.
    """
    lowered = [str(arg).lower() for arg in args]
    first = lowered[0] if lowered else None
    pair = " ".join(lowered[:2]) if len(lowered) >= 2 else None
    flags = {arg.split("=", 1)[0] for arg in lowered if arg.startswith("--")}
    for token in tokens:
        token = token.lower()
        if token.startswith("--"):
            if token in flags:
                return True
        elif first == token or (pair is not None and token == pair):
            return True
    return False


def _normalize(spec) -> dict:
    if isinstance(spec, str):
        return {"default": spec}
    if isinstance(spec, dict):
        return spec
    return {"default": str(spec)}


def _lookup(key: str, config: dict) -> tuple[dict | None, str]:
    commands = ((config or {}).get("cli") or {}).get("commands")
    if isinstance(commands, dict):
        for name, spec in commands.items():
            if _norm(name) == key:
                return _normalize(spec), "harness.yaml"
    if key in BUILTIN:
        return BUILTIN[key], "padrão"
    return None, ""


def _intent(value) -> str | None:
    text = str(value or "write").strip().lower()
    return text if text in INTENTS else None


def _resolve(spec: dict, args: list[str], source: str) -> Classification:
    reason = str(spec.get("reason") or "")
    default = _intent(spec.get("default"))
    invalid = default is None
    if invalid:
        default = "write"

    chosen = default
    for key, intent in _RULE_KEYS:
        if _matches(_tokens(spec.get(key)), args):
            chosen = intent
            break

    if chosen == "denied":
        reason = reason or f"negado pela classificação ({source})"
    elif chosen == "destructive":
        reason = reason or "comando destrutivo"
    else:
        reason = ""
    if invalid and chosen == default:
        reason = f"classificação inválida ({spec.get('default')!r}); tratado como write"
    return Classification(chosen, reason, source)


def classify(name: str, args: list[str], config: dict) -> Classification:
    """Classificação efetiva de ``name`` chamado com ``args``."""
    key = _norm(name)
    fixed = _fixed_denial(key, args)
    if fixed:
        return Classification("denied", fixed, "bloqueio fixo")

    spec, source = _lookup(key, config)
    if spec is not None:
        return _resolve(spec, list(args or []), source)

    return Classification(
        cli_settings(config)["default_intent"], "comando sem classificação", "padrão"
    )


def describe(name: str, config: dict) -> tuple[str, str]:
    """(rótulo, nota) de um comando para ``cli:list`` e para o prompt.

    O rótulo começa pelo intent padrão e acrescenta as regras por argumento,
    ex.: ``write; read: list; destructive: --install``.
    """
    key = _norm(name)
    fixed = _fixed_denial(key)
    if fixed:
        return "denied", fixed

    spec, source = _lookup(key, config)
    if spec is None:
        base = classify(name, [], config)
        return base.intent, base.reason

    base = _resolve(spec, [], source)
    parts = [base.intent]
    for key_rule, intent in _RULE_KEYS:
        tokens = _tokens(spec.get(key_rule))
        if tokens:
            parts.append(f"{intent}: {', '.join(tokens)}")
    note = base.reason
    if not note and any(_tokens(spec.get(k)) for k in ("denied_when", "destructive_when")):
        note = str(spec.get("reason") or "")
    return "; ".join(parts), note
