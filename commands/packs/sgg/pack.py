"""Pack ``/sgg``: comandos do dia a dia do SGG (privado, fora do repositório público)."""

from core.packs.args import Action, Option
from core.packs.manifest import PackManifest, SubCommand

_H = "commands.packs.sgg.handlers"

PACK = PackManifest(
    COMMAND="sgg",
    DESCRIPTION="Rotinas do SGG: ZIP de arquivos, homologação, SQL, branches e atividades",
    CONFIG_SECTION="sgg",
    SUBS={
        "make-zip": SubCommand(
            "",
            f"{_H}.make_zip:run",
            "ZIP de arquivos/pastas do SGG, com caminhos relativos à raiz",
            options=(
                Option(
                    "files",
                    type="list",
                    metavar="a,b",
                    help="arquivos relativos à raiz (vírgula ou --files repetido)",
                ),
                Option(
                    "folders",
                    type="list",
                    metavar="a,b",
                    help="pastas relativas à raiz (inclui todo o conteúdo)",
                ),
                Option("root", metavar="pasta", help="padrão: sgg.root da config"),
                Option(
                    "output",
                    metavar="arquivo.zip",
                    help="padrão: sgg_YYYYMMDD_HHMMSS.zip na pasta atual",
                ),
            ),
        ),
        "homolog": SubCommand(
            "",
            f"{_H}.homolog:run",
            "Cria ou remove um ambiente temporário de homologação",
            actions=(
                Action("create", "Copia o SGG para <www_root>/<env> e ajusta o login"),
                Action("destroy", "Remove <www_root>/<env>"),
            ),
            options=(Option("env", required=True, metavar="nome"),),
        ),
        "compare-sql": SubCommand(
            "",
            f"{_H}.compare_sql:run",
            "Conflitos entre o SQL proposto (origem) e o atual (destino)",
            options=(
                Option("origem", metavar="arquivo", help="SQL proposto (ISO-8859-1, uma linha)"),
                Option("destino", metavar="arquivo", help="SQL atual (ISO-8859-1, uma linha)"),
                Option(
                    "limiar",
                    type="float",
                    default=0.8,
                    metavar="0-1",
                    help="fração mínima do SQL atual que deve permanecer no proposto",
                ),
            ),
        ),
        "limpar-branches": SubCommand(
            "",
            f"{_H}.branches:run",
            "Remove branches locais/remotas a partir dos commits de um autor",
            options=(
                Option("autor", required=True, metavar="email"),
                Option("root", metavar="pasta", help="padrão: sgg.root da config"),
                Option("branch", metavar="nome", help="branch de análise (padrão: master ou main)"),
                Option("apenas-local", type="bool", help="não remove as branches do origin"),
                Option("desde", metavar="data", help="ex.: 2026-07-01"),
                Option("ate", metavar="data", help="ex.: 2026-07-31"),
            ),
        ),
        "atividades": SubCommand(
            "",
            f"{_H}.atividades:run",
            "Calendário HTML com os cards do CodeTask e os commits do git log",
            options=(
                Option(
                    "codetask-files",
                    type="list",
                    metavar="a.zip,b.zip",
                    help="ZIPs do painel CodeTask (vírgula, ';' ou opção repetida)",
                ),
                Option("git-log-csv", metavar="log.csv"),
                Option("output", metavar="pasta", help="padrão: pasta atual"),
                Option("usuario", metavar="login"),
            ),
        ),
        "pdf-to-md": SubCommand(
            "",
            f"{_H}.pdf:run",
            "Converte um PDF para Markdown (PyMuPDF4LLM)",
            options=(
                Option("input", required=True, metavar="arquivo.pdf"),
                Option("output", metavar="arquivo.md"),
                Option("pages", metavar="1,2,3"),
                Option("write-images", type="bool", help="exporta imagens para <nome>_assets"),
            ),
        ),
    },
)
