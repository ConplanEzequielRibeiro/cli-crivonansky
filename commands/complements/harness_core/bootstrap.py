"""Checagem das dependências Python do harness.

O harness **não** altera mais o ``sys.path`` do processo. As dependências
(PyYAML, pyperclip, sqlglot e, opcionalmente, ast-grep-py) ficam no
``requirements-harness.txt`` da raiz e devem estar no interpretador que roda o
CLI; o ``/harness install`` instala esse arquivo no venv do host.
"""

import importlib.util
import sys

DEFAULT_REQUIRED = ("yaml", "sqlglot", "pyperclip")
REQUIREMENTS = "requirements-harness.txt"


def _available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, AttributeError, ValueError):
        return False


def missing(required=DEFAULT_REQUIRED) -> list[str]:
    return [name for name in required if not _available(name)]


def hint(missing_names=None) -> str:
    names = ", ".join(missing_names or missing()) or "dependências do harness"
    return (
        f"{names} não instaladas no interpretador atual ({sys.executable}). "
        f"Rode `pip install -r {REQUIREMENTS}` ou `/harness install`."
    )


def ensure_deps(required=DEFAULT_REQUIRED) -> bool:
    """``True`` quando as dependências estão importáveis; não mexe no ``sys.path``."""
    return not missing(required)
