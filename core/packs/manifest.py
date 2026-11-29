"""Manifesto declarativo de um pack de comando.

Um pack é um domínio (``docker``, ``web``, ``dev``...) exposto como **um** comando:
``/<COMMAND> <sub>``. O manifesto é composto apenas por constantes; os handlers
ficam em módulos separados e só são importados quando o subcomando é executado.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from typing import Callable


@dataclass(frozen=True)
class SubCommand:
    """Um subcomando do pack e o handler que o implementa.

    ``target`` usa o formato ``modulo.completo:funcao``; o import é feito em
    :meth:`load`, mantendo ``/help`` e o dropdown da TUI leves.
    """

    usage: str
    target: str
    description: str = ""

    def load(self) -> Callable:
        module_path, _, attr = self.target.partition(":")
        if not module_path or not attr:
            raise ValueError(
                f"target inválido: {self.target!r} (use 'modulo.completo:funcao')"
            )
        return getattr(import_module(module_path), attr)


@dataclass(frozen=True)
class PackManifest:
    """Contrato de um pack.

    A validação acontece na construção: um manifesto inconsistente falha antes de
    qualquer comando ser registrado.
    """

    COMMAND: str
    DESCRIPTION: str
    SUBS: dict[str, SubCommand]
    PLATFORM: str | None = None
    EXTRAS: tuple[str, ...] = ()
    CONFIG_SECTION: str | None = None

    def __post_init__(self) -> None:
        if not self.COMMAND or any(ch in self.COMMAND for ch in "/ "):
            raise ValueError(f"COMMAND inválido: {self.COMMAND!r}")

        if not self.SUBS:
            raise ValueError(f"pack {self.COMMAND}: nenhum subcomando declarado")

        for sub in self.SUBS:
            if not sub or sub != sub.strip().lower() or sub.startswith("-"):
                raise ValueError(
                    f"pack {self.COMMAND}: subcomando inválido: {sub!r}"
                )
            spec = self.SUBS[sub]
            if not spec.usage or not spec.target:
                raise ValueError(
                    f"pack {self.COMMAND}: subcomando {sub!r} sem usage/target"
                )
