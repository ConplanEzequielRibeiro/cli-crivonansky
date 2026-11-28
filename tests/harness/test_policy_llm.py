"""Política por origem: blocos do LLM não executam shell/py/docker (T03)."""

from commands.complements.harness_core.contract import CommandBlock
from commands.complements.harness_core.policy import check_policy, llm_task_denied
from commands.complements.harness_core.task_types import TaskSpec


def _spec(intent="read"):
    return TaskSpec(name="t", intent=intent, description="", required=[], optional=[],
                    handler=lambda ctx, params: None)


def _block(task):
    return CommandBlock(raw="", id="c-1", task=task, intent=None, params={})


def test_llm_origin_denies_shell_py_docker_by_default():
    for task in ("shell:run", "py:run", "docker:exec"):
        decision, reason = check_policy(_block(task), _spec(), {}, True, False, False, origin="llm")
        assert decision == "deny"
        assert "linha de comando" in reason


def test_user_origin_is_not_denied():
    decision, _ = check_policy(_block("shell:run"), _spec(), {}, True, True, False, origin="user")

    assert decision == "allow"


def test_origin_defaults_from_yes_allowed():
    assert check_policy(_block("py:run"), _spec(), {}, True, False, False)[0] == "deny"
    assert check_policy(_block("py:run"), _spec(), {}, True, True, False)[0] == "allow"


def test_llm_allowed_tasks_wins_over_denied():
    policy = {"llm_allowed_tasks": ["code:read"], "llm_denied_tasks": []}

    assert llm_task_denied(policy, "code:read") is None
    assert "llm_allowed_tasks" in llm_task_denied(policy, "code:search")


def test_custom_denied_list_replaces_default():
    policy = {"llm_denied_tasks": ["patch:apply"]}

    assert llm_task_denied(policy, "patch:apply")
    assert llm_task_denied(policy, "shell:run") is None


def test_pack_denied_uses_manifest_default_without_policy_key():
    from types import SimpleNamespace

    from commands.complements.harness_core.policy import llm_pack_denied

    manifest = SimpleNamespace(DEFAULT_LLM_DENIED=["shell:run", "git:run"])

    assert llm_pack_denied({}, manifest, "shell:run")
    assert llm_pack_denied({}, manifest, "git:run")
    assert not llm_pack_denied({}, manifest, "logs:tail")


def test_pack_denied_policy_key_replaces_manifest_default():
    from types import SimpleNamespace

    from commands.complements.harness_core.policy import llm_pack_denied

    manifest = SimpleNamespace(DEFAULT_LLM_DENIED=["shell:run", "git:run"])

    assert not llm_pack_denied({"llm_denied_tasks": []}, manifest, "shell:run")
    assert llm_pack_denied({"llm_denied_tasks": ["git:run"]}, manifest, "git:run")
    assert not llm_pack_denied({"llm_denied_tasks": ["git:run"]}, manifest, "shell:run")


def test_effective_denied_reports_source_and_released_tasks():
    from types import SimpleNamespace

    from commands.complements.harness_core.policy import (
        effective_llm_denied,
        released_llm_tasks,
    )

    manifest = SimpleNamespace(DEFAULT_LLM_DENIED=["shell:run", "git:run", "watch:clip"])
    policy = {"llm_denied_tasks": ["shell:run"]}

    denied, source = effective_llm_denied(policy, manifest)

    assert denied == ["shell:run"]
    assert "substitui" in source
    assert released_llm_tasks(policy, manifest) == ["git:run", "watch:clip"]


def test_effective_denied_uses_manifest_default_without_key():
    from types import SimpleNamespace

    from commands.complements.harness_core.policy import (
        effective_llm_denied,
        released_llm_tasks,
    )

    manifest = SimpleNamespace(DEFAULT_LLM_DENIED=["shell:run", "git:run"])

    denied, source = effective_llm_denied({}, manifest)

    assert denied == ["shell:run", "git:run"]
    assert source == "padrao do pack"
    assert released_llm_tasks({}, manifest) == []


def test_released_is_empty_with_allowlist():
    from types import SimpleNamespace

    from commands.complements.harness_core.policy import released_llm_tasks

    manifest = SimpleNamespace(DEFAULT_LLM_DENIED=["shell:run"])
    policy = {"llm_allowed_tasks": ["logs:tail"], "llm_denied_tasks": []}

    assert released_llm_tasks(policy, manifest) == []


def test_pack_denied_allowed_list_defers_to_policy():
    from types import SimpleNamespace

    from commands.complements.harness_core.policy import llm_pack_denied

    manifest = SimpleNamespace(DEFAULT_LLM_DENIED=["shell:run"])
    policy = {"llm_allowed_tasks": ["shell:run"], "llm_denied_tasks": ["shell:run"]}

    assert not llm_pack_denied(policy, manifest, "shell:run")
    assert llm_task_denied(policy, "shell:run") is None
