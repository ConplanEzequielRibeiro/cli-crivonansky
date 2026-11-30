"""Executa handlers do pack ``/sgg`` com o mesmo parse de argumentos do dispatcher."""

import contextlib
import io

from commands.packs.sgg.pack import PACK
from core.packs import args as packargs


def call(sub, argv):
    """Devolve ``((sucesso, dados), saida)`` do handler de ``/sgg <sub>``."""
    spec = PACK.SUBS[sub]
    parsed = packargs.parse(spec, list(argv))
    handler = spec.load()
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        resultado = handler(PACK, parsed)
    return resultado, saida.getvalue()
