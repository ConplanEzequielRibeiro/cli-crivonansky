"""Pack ``/db``: utilitários de banco (dumps MySQL)."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="db",
    DESCRIPTION="Utilitários de banco de dados (dumps MySQL)",
    SUBS={
        "tools": SubCommand(
            "--optimize <dump.sql> | --install <dump.sql> [--host] [--user] "
            "[--password] [--database] [--port]",
            "commands.packs.db.handlers.tools:run",
            "Otimiza ou instala um dump MySQL em uma nova janela",
        ),
    },
)
