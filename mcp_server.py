"""Fachada do servidor MCP nativo do Crivonansky.

A implementação vive em :mod:`core.mcp.server`; este arquivo permanece na raiz
para preservar o comando configurado no OpenCode (``.opencode/opencode.jsonc``).

Teste sem cliente MCP: ``python mcp_server.py --selftest``.
"""

from core.mcp.server import main

if __name__ == "__main__":
    raise SystemExit(main())
