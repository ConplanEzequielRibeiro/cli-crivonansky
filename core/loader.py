import os
import sys
import importlib
import inspect

from core.command import Command
from core.packs.registry import load_packs

# Raiz do projeto (diretório que contém `core/` e `commands/`), para que o
# loader não dependa do diretório atual.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_commands(registry, context, package="commands"):
    package_path = os.path.join(PROJECT_ROOT, package.replace(".", os.sep))

    if PROJECT_ROOT not in sys.path:
        sys.path.insert(0, PROJECT_ROOT)

    for file in os.listdir(package_path):
        if file.endswith(".py") and not file.startswith("__"):
            module_name = f"{package}.{file[:-3]}"
            module = importlib.import_module(module_name)

            for _, obj in inspect.getmembers(module):
                if (
                    inspect.isclass(obj)
                    and issubclass(obj, Command)
                    and obj is not Command
                ):
                    instance = obj()
                    instance.context = context

                    name = instance.name
                    if not name.startswith("/"):
                        name = f"/{name}"
                    registry.register(name, instance)

    # Packs: um comando por domínio (+ aliases deprecados), em commands/packs/.
    load_packs(registry, context)
