"""Handler do ``/harness hooks``: hooks de git do workspace."""

from __future__ import annotations


def run(pack, args):
    from commands.complements.harness import hooks
    from commands.complements.harness_core.engine import HarnessEngine

    action = args.action or "status"
    engine = HarnessEngine(config_path=args.get("config"), interactive=False)

    if action == "install":
        installed = hooks.install(engine.config)
        print(f"hooks instalados: {', '.join(installed)}")
        return True, {"installed": installed}

    if action == "uninstall":
        removed = hooks.uninstall(engine.config)
        print(f"hooks removidos: {', '.join(removed) if removed else 'nenhum'}")
        return True, {"removed": removed}

    if action == "status":
        state = hooks.status(engine.config)
        for name in ("post-commit", "post-merge"):
            print(f"{name}: {'instalado' if state.get(name) else 'ausente'}")
        print(f"log: {state['log']}")
        return True, state

    print(f"[harness] acao de hooks desconhecida: {action}")
    return False, {"error": "acao desconhecida"}
