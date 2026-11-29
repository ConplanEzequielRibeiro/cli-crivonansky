"""Inventário congelado das tarefas de mapeamento (escopo do /harness)."""

import hashlib
import json
from collections import Counter

import pytest

from commands.complements.harness_core import packs
from commands.complements.harness_core.catalog import all_tasks, load_tasks

# Snapshot limpo no import do módulo: os testes de engine registram tarefas
# ``test:*`` dentro das funções, então não contaminam este retrato.
load_tasks()
_CATALOG = {spec.name: spec for spec in all_tasks()}

# nome -> (intent, required, optional), exatamente como registrado hoje.
EXPECTED = {
    "audit:removal": ("write", ["target"], ["kind", "matcher", "write", "json"]),
    "audit:verify": ("read", [], ["ledger", "fail_on_leftovers", "json"]),
    "code:brief": (
        "read",
        [],
        ["path", "table", "symbol", "dir", "changed", "mode", "budget", "max_paths", "max_tables", "json"],
    ),
    "code:outline": ("read", ["file"], []),
    "code:read": ("read", ["file"], ["start", "end", "max_lines"]),
    "code:search": ("read", ["pattern"], ["path", "glob", "max_results", "scope"]),
    "code:skeleton": (
        "read",
        [],
        ["full", "level", "path", "exclude", "split_map", "map_part_chars", "part"],
    ),
    "code:symbol": ("read", ["name"], ["kind", "max_results"]),
    "context:pack": ("read", ["files"], ["ranges", "budget"]),
    "db:links": ("read", [], ["file", "table", "max_file_mb"]),
    "db:query": ("read", ["sql"], ["limit"]),
    "db:schema": ("read", ["table"], []),
    "db:snapshot": ("read", [], ["source"]),
    "env:check": ("read", [], []),
    "graph:stats": ("read", [], ["json"]),
    "knowledge:verify": ("read", [], ["deep", "fail_on_dirty", "json"]),
    "prompt": ("read", [], []),
}

OWNER = {name: ("core" if name in ("env:check", "prompt") else "harness") for name in EXPECTED}

# Hash de EXPECTED (nome -> [intent, required, optional]). Qualquer mudança de
# assinatura exige atualizar este valor de forma explícita.
CONTRACT_SHA256 = "bf65e7ef26029676e2fc4119c22f7e40f701467db2e80d547082aec4960cbdc4"


def _catalog():
    return _CATALOG


def test_inventory_count():
    assert len(_catalog()) == 17


def test_inventory_matches_frozen_names():
    assert set(_catalog()) == set(EXPECTED)


def test_signatures_are_frozen():
    catalog = _catalog()
    for name, (intent, required, optional) in EXPECTED.items():
        spec = catalog[name]
        assert (spec.intent, spec.required, spec.optional) == (
            intent,
            required,
            optional,
        ), name


def test_owner_map_covers_every_task():
    assert set(packs.owner_map()) == set(EXPECTED)
    assert set(packs.owner_map().values()) <= {"harness", "core"}


def test_target_pack_distribution():
    assert Counter(packs.owner_map().values()) == {"harness": 15, "core": 2}


def test_manifest_owner_map_matches_frozen_owner():
    assert packs.owner_map() == OWNER


def test_task_spec_pack_matches_owner():
    for name, spec in _catalog().items():
        assert spec.pack == OWNER[name], name


def test_owner_of_representative_tasks():
    assert packs.owner_of("code:search") == "harness"
    assert packs.owner_of("env:check") == "core"
    assert packs.owner_of("prompt") == "core"
    assert packs.owner_of("shell:run") is None
    assert packs.owner_of("patch:apply") is None
    assert packs.owner_of("inexistente") is None


def test_duplicate_owner_is_rejected():
    with pytest.raises(ValueError, match="tarefa duplicada: x"):
        packs.build_owner([("a", ["x"]), ("b", ["x"])])


def test_contract_hash_is_stable():
    payload = json.dumps(
        {name: list(signature) for name, signature in EXPECTED.items()},
        sort_keys=True,
        ensure_ascii=False,
    )
    assert hashlib.sha256(payload.encode("utf-8")).hexdigest() == CONTRACT_SHA256


def test_plugin_enabled_default_and_disabled():
    assert packs.is_enabled({}, "harness")
    assert packs.is_enabled({"plugins": {"harness": {"enabled": True}}}, "harness")
    assert not packs.is_enabled({"plugins": {"harness": {"enabled": False}}}, "harness")
