"""Parsing comum do harness: ``harness_core/args.py``."""

import pytest

from commands.complements.harness_core.args import extract_config, parse_run_args
from core.packs.args import ArgError


def test_parse_run_args_converts_kebab_to_snake():
    task, params, flags = parse_run_args(
        ["code:skeleton", "--split-map=true", "--level", "map"]
    )

    assert task == "code:skeleton"
    assert params == {"split_map": "true", "level": "map"}
    assert flags == {"yes": False, "dry_run": False, "no_clipboard": False}


def test_parse_run_args_boolean_flag_without_value():
    task, params, _ = parse_run_args(["code:brief", "--json"])

    assert task == "code:brief"
    assert params == {"json": True}


def test_parse_run_args_global_flags():
    task, params, flags = parse_run_args(["code:skeleton", "--yes", "--dry-run"])

    assert task == "code:skeleton"
    assert params == {}
    assert flags == {"yes": True, "dry_run": True, "no_clipboard": False}


def test_parse_run_args_rejects_param_alias():
    with pytest.raises(ArgError) as info:
        parse_run_args(["code:skeleton", "--param", "level=map"])

    assert info.value.kind == "unknown_option"
    assert "--param" in info.value.message


def test_parse_run_args_rejects_second_positional():
    with pytest.raises(ArgError) as info:
        parse_run_args(["code:skeleton", "extra"])

    assert info.value.kind == "unexpected_argument"
    assert info.value.extra["argument"] == "extra"


def test_parse_run_args_allows_value_with_equals():
    _, params, _ = parse_run_args(["code:read", "--path=a=b/c"])

    assert params == {"path": "a=b/c"}


def test_extract_config_both_forms():
    path, args = extract_config(["--config", "x.yaml", "run", "code:skeleton"])
    assert path == "x.yaml"
    assert args == ["run", "code:skeleton"]

    path, args = extract_config(["--config=x.yaml", "run"])
    assert path == "x.yaml"
    assert args == ["run"]
