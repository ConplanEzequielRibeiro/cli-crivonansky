"""Packs de comando (um comando por domínio).

Cada pasta aqui pode conter um ``pack.py`` expondo ``PACK = PackManifest(...)``.
O loader (``core/packs/registry.py``) registra um comando por pack e um por alias.
"""
