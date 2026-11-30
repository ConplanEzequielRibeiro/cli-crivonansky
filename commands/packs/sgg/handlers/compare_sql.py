"""``/sgg compare-sql``: conflitos entre o SQL proposto (origem) e o atual (destino).

Contrato de retorno: ``dados['status']`` em ``sem_alteracoes``, ``sem_conflitos``,
``revisar``, ``incompativel`` ou ``falha``. ``--origem``/``--destino`` são validados
aqui (e não no schema) para que a ausência também devolva ``status: falha``.
"""

from rich.markup import escape

from commands.packs.sgg.lib.comparador_sql import (
    FalhaEntrada,
    compararArquivos,
    limiarPadrao,
)

AJUDA = (
    "Uso: /sgg compare-sql --origem <arquivo> --destino <arquivo> [--limiar 0.8]"
)


def run(pack, parsed):
    caminhoOrigem = parsed["origem"]
    caminhoDestino = parsed["destino"]
    if not caminhoOrigem or not caminhoDestino:
        return _falhar(f"informe --origem e --destino.\n{AJUDA}")

    limiar = parsed["limiar"]
    if limiar is None:
        limiar = limiarPadrao
    if limiar <= 0 or limiar > 1:
        return _falhar("--limiar deve ser um número entre 0 (exclusivo) e 1")

    try:
        resultado = compararArquivos(caminhoOrigem, caminhoDestino, limiar)
    except FalhaEntrada as falha:
        return _falhar(str(falha))

    _imprimirResultado(resultado)
    return resultado["status"] in ("sem_alteracoes", "sem_conflitos"), resultado


def _falhar(mensagem):
    print(f"[red]FALHA: {escape(mensagem)}[/red]")
    return False, {"status": "falha", "erro": mensagem}


def _imprimirResultado(resultado):
    status = resultado["status"]
    percentual = f"{resultado['preservacao'] * 100:.1f}%"
    if status == "sem_alteracoes":
        print("[green]SEM ALTERAÇÕES: os SQLs são idênticos (desconsiderando espaços).[/green]")
        return
    if status == "incompativel":
        limiarPercentual = f"{resultado['limiar'] * 100:.1f}%"
        print(f"[red]INCOMPATÍVEL: apenas {percentual} do SQL atual permanece no proposto (mínimo: {limiarPercentual}).[/red]")
        print("[red]Os SQLs são diferentes demais para uma análise de conflitos; a revisão precisa ser manual.[/red]")
        return

    if resultado["inclusoes"]:
        print("[yellow]INCLUSÕES PROPOSTAS (não afetam o que existe hoje):[/yellow]\n")
        for numero, modificacao in enumerate(resultado["inclusoes"], start=1):
            _imprimirModificacao(numero, modificacao)
    if resultado["conflitos"]:
        print("[yellow]POTENCIAIS CONFLITOS (trechos do SQL atual removidos ou substituídos):[/yellow]\n")
        for numero, modificacao in enumerate(resultado["conflitos"], start=1):
            _imprimirModificacao(numero, modificacao)

    totalInclusoes = len(resultado["inclusoes"])
    totalConflitos = len(resultado["conflitos"])
    resumo = f"{totalInclusoes} inclusão(ões), {totalConflitos} potencial(is) conflito(s); {percentual} do SQL atual permanece no proposto."
    if status == "revisar":
        print(f"[red]REVISAR: {resumo}[/red]")
        print("Confirme se cada trecho removido ou substituído foi intencional, ou se é uma alteração do SQL atual que o proposto não considerou.")
        return
    print(f"[green]SEM CONFLITOS: {resumo}[/green]")


def _imprimirModificacao(numero, modificacao):
    contexto = escape(modificacao["contexto"]) or "(início do SQL)"
    print(f"{numero}. após: ...{contexto}")
    if modificacao["removido"]:
        print(f"   atual (destino) : [red]{escape(modificacao['removido'])}[/red]")
    incluido = escape(modificacao["incluido"]) if modificacao["incluido"] else "(removido)"
    print(f"   proposto (origem): [green]{incluido}[/green]")
    print()
