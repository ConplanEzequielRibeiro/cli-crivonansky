"""Seção ``sgg`` do ``crivonansky.json`` / ``crivonansky.local.json``.

Chaves (todas opcionais; os padrões são os caminhos do ambiente da empresa):

- ``root``: raiz do código do SGG (``make-zip``, ``limpar-branches``, base do ``homolog``);
- ``www_root``: pasta onde o ``homolog`` cria os ambientes temporários;
- ``seven_zip``: caminho do ``7z.exe`` (a variável ``SEVEN_ZIP_PATH`` também vale).
"""

from __future__ import annotations

from core.packs.config import load_config

DEFAULT_ROOT = "C:/AmbienteDev/www/SGG"
DEFAULT_WWW_ROOT = "C:/AmbienteDev/www"


def sgg_config(config: dict | None = None) -> dict:
    config = load_config() if config is None else config
    node = config.get("sgg")
    return node if isinstance(node, dict) else {}


def _text(node: dict, key: str, default: str = "") -> str:
    value = node.get(key)
    return value.strip() if isinstance(value, str) and value.strip() else default


def sgg_root(config: dict | None = None) -> str:
    return _text(sgg_config(config), "root", DEFAULT_ROOT)


def www_root(config: dict | None = None) -> str:
    return _text(sgg_config(config), "www_root", DEFAULT_WWW_ROOT)


def seven_zip(config: dict | None = None) -> str:
    return _text(sgg_config(config), "seven_zip")
