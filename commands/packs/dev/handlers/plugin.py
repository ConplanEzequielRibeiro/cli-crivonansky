"""``/dev plugin``: gera o scaffold de um pack."""

import os

PACK_TEMPLATE = '''"""Pack ``/__NAME__``."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="__NAME__",
    DESCRIPTION="Descreva o que este pack faz",
    SUBS={
        "run": SubCommand(
            "<args>",
            "commands.packs.__FOLDER__.handlers.main:run",
            "Descreva este subcomando",
        ),
    },
)
'''

HANDLER_TEMPLATE = '''"""Handler de ``/__NAME__ run``."""


def run(pack, args):
    parsed = pack.parse_args(args)
    print("Executando __NAME__")

    # Exemplo de args:
    print("Args:", parsed)

    # Retorno padrão: (sucesso: bool, dados: dict | None)
    return True, {"args": parsed}
'''


def run(pack, args):
    parsed = pack.parse_args(args)

    name = parsed.get("name")

    if not name:
        print("[erro] Informe o nome (--name)")
        return False, {"error": "informe o nome"}

    if "_" in name or any(c.isspace() for c in name):
        print("[erro] O nome não pode conter sublinhados (_) ou espaços em branco.")
        return False, {"error": "nome do comando inválido"}

    return _create_pack(name)


def _create_pack(name: str):
    folder = name.replace("-", "_").lower()
    base = os.path.join("commands", "packs", folder)

    if os.path.exists(base):
        print(f"[erro] Pack já existe: {base}")
        return False, {"error": "pack já existe", "path": base}

    files = {
        os.path.join(base, "__init__.py"): f'"""Pack ``/{name}``."""\n',
        os.path.join(base, "pack.py"): (
            PACK_TEMPLATE.replace("__NAME__", name).replace("__FOLDER__", folder)
        ),
        os.path.join(base, "handlers", "__init__.py"): (
            f'"""Handlers do pack ``/{name}``."""\n'
        ),
        os.path.join(base, "handlers", "main.py"): HANDLER_TEMPLATE.replace(
            "__NAME__", name
        ),
    }

    try:
        for path, content in files.items():
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
    except OSError as exc:
        print(f"[erro] Falha ao criar o pack: {exc}")
        return False, {"error": str(exc), "path": base}

    print(f"✅ Pack criado: {base}")
    print(f"Uso: /{name} run ...")
    return True, {"name": name, "kind": "pack", "path": base}
