"""Gera a seção ``harness`` no ``crivonansky.local.json``.

Chamado pelo ``install.ps1`` depois de criar o venv do plugin, para que a
seção fique com caminhos absolutos (independentes do diretório atual). O
``harness.yaml`` legado continua sendo aceito na leitura.
"""

import argparse
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))

from config_template import write_default_config  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="sobrescreve o config")
    args = parser.parse_args()

    target = write_default_config(PLUGIN_ROOT, force=args.force)
    print(f"config: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
