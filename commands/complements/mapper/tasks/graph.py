"""Tarefa graph:stats (M1.7)."""

import json

from .. import graphdb
from commands.complements.mapper_core.catalog import register
from commands.complements.mapper_core.task_types import TaskResult, TaskSpec
from commands.complements.mapper_core.util import as_bool


def handle_stats(ctx, params):
    data = graphdb.stats(ctx)
    if as_bool(params.get("json")):
        details = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        details = "\n".join(f"- {key}: {value}" for key, value in data.items())
    return TaskResult(
        True,
        f"store: {data['files']} arquivo(s), {data['table_ops']} operação(ões)",
        details=details,
    )


register(
    TaskSpec(
        name="graph:stats",
        pack="mapper",
        intent="read",
        description="Mostra contagens do store SQLite (arquivos, símbolos, operações, FKs)",
        required=[],
        optional=["json"],
        handler=handle_stats,
    )
)
