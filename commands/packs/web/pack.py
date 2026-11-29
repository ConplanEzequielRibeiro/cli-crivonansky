"""Pack ``/web``: conversão de páginas web em Markdown."""

from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="web",
    DESCRIPTION="Converte e captura páginas web como Markdown",
    CONFIG_SECTION="web",
    EXTRAS=("requests", "beautifulsoup4", "markdownify", "selenium"),
    SUBS={
        "convert": SubCommand(
            "--site <url> [--format md]",
            "commands.packs.web.handlers.convert:run",
            "Faz scraping de uma URL e grava o conteúdo em Markdown",
        ),
        "capture": SubCommand(
            "start | capture | stop [--format md]",
            "commands.packs.web.handlers.capture:run",
            "Abre um Chrome controlado e captura a página atual",
        ),
    },
)
