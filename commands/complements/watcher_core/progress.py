"""Canal de progresso do watcher (TUI e terminal em modo ``--foreground``).

O ``CommandExecutor`` captura o stdout; por isso o loop publica cada evento por
um sink registrado pela TUI (ou por ``stderr`` quando ele é um terminal).
"""

from __future__ import annotations

import sys

_sink = None


def set_sink(callback) -> None:
    global _sink
    _sink = callback


def clear_sink(callback=None) -> None:
    global _sink
    if callback is None or _sink == callback:
        _sink = None


def publish(line: str) -> None:
    if not line:
        return
    if _sink is not None:
        try:
            _sink(line)
            return
        except Exception:  # noqa: BLE001 - progresso nunca derruba o loop
            pass
    stream = sys.stderr
    try:
        if stream is not None and stream.isatty():
            print(line, file=stream, flush=True)
    except Exception:  # noqa: BLE001
        pass
