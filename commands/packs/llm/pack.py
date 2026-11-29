"""Pack ``/llm``: envio de prompts para o CapoeiraHost."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="llm",
    DESCRIPTION="Envia prompts para o LLM via API do CapoeiraHost",
    CONFIG_SECTION="llm",
    EXTRAS=("requests",),
    SUBS={
        "send": SubCommand(
            '--prompt "<texto>" [--host] [--port] [--model] [--system] '
            "[--new-chat] [--timeout]",
            "commands.packs.llm.handlers.send:run",
            "Envia um prompt em texto plano e imprime a resposta",
        ),
    },
)
