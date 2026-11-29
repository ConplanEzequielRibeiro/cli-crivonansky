"""Caminhos compartilhados do mapper (workspace, venv e home)."""

import os
from pathlib import Path

COMPLEMENTS = Path(__file__).resolve().parent.parent
MAPPER_HOME = Path(
    os.environ.get("MAPPER_HOME") or os.environ.get("MAPPER_HOME") or COMPLEMENTS / "mapper"
)
WORKSPACE = Path(
    os.environ.get("MAPPER_WORKSPACE")
    or os.environ.get("MAPPER_WORKSPACE")
    or MAPPER_HOME / "workspace"
)
VENV = MAPPER_HOME / ".venv"
