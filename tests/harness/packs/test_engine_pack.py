"""Engine com escopo de pack: nega tarefa de outro dono e aplica o default do LLM."""

from commands.complements.harness_core.engine import HarnessEngine


def _config(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    return {
        "workspace": str(tmp_path / "ws"),
        "legacy": {"repo_path": str(repo)},
        "output": {"default_sinks": ["stdout"]},
        "policy": {},
    }


def _block(task, params=""):
    if not params:
        return f"harness: 1\ntask: {task}\nparams: {{}}\n"
    body = "\n".join(f"  {line}" for line in params.splitlines())
    return f"harness: 1\ntask: {task}\nparams:\n{body}\n"


def test_harness_pack_allows_the_whole_family(tmp_path):
    engine = HarnessEngine(
        config=_config(tmp_path), interactive=False, yes=True, dry_run=True, pack="harness"
    )

    _text, status = engine.handle_block(
        _block("shell:run", "command: echo x"), yes_allowed=True
    )

    assert status == "success"


def test_scoped_pack_denies_foreign_task(tmp_path):
    engine = HarnessEngine(
        config=_config(tmp_path),
        interactive=False,
        yes=True,
        dry_run=True,
        pack="harness_exec",
    )

    text, status = engine.handle_block(
        _block("code:search", "pattern: x"), yes_allowed=True
    )

    assert status == "denied"
    assert "não pertence a esta capacidade" in text
    assert "sem `--capability`" in text


def test_core_task_is_allowed_in_any_pack(tmp_path):
    engine = HarnessEngine(config=_config(tmp_path), interactive=False, dry_run=True, pack="harness")

    _text, status = engine.handle_block(_block("prompt"))

    assert status == "success"


def test_default_llm_denied_is_enforced_for_pack(tmp_path):
    engine = HarnessEngine(
        config=_config(tmp_path), interactive=False, dry_run=True, pack="harness_exec"
    )

    text, status = engine.handle_block(_block("shell:run", "command: echo x"))

    assert status == "denied"
    assert "bloco do LLM" in text


def test_user_can_run_pack_task(tmp_path):
    engine = HarnessEngine(
        config=_config(tmp_path),
        interactive=False,
        yes=True,
        dry_run=True,
        pack="harness_exec",
    )

    _text, status = engine.handle_block(
        _block("shell:run", "command: echo x"), yes_allowed=True
    )

    assert status == "success"


def _llm_engine(tmp_path, policy):
    config = _config(tmp_path)
    config["policy"] = policy
    return HarnessEngine(config=config, interactive=True, dry_run=True, pack="harness_exec")


def _with_confirm(answer, calls):
    from commands.complements.harness_core import engine as engine_module

    def handler(task, params, preview):
        calls.append(task)
        return answer

    engine_module.set_confirm_handler(handler)
    return engine_module


def test_empty_llm_denied_tasks_releases_pack_default(tmp_path):
    calls = []
    engine_module = _with_confirm(True, calls)
    try:
        engine = _llm_engine(tmp_path, {"llm_denied_tasks": []})
        _text, status = engine.handle_block(_block("shell:run", "command: echo x"))
    finally:
        engine_module.set_confirm_handler(None)

    assert status == "success"
    assert calls == ["shell:run"]


def test_llm_denied_tasks_replaces_pack_default(tmp_path):
    calls = []
    engine_module = _with_confirm(True, calls)
    try:
        engine = _llm_engine(tmp_path, {"llm_denied_tasks": ["git:run"]})
        _text, denied = engine.handle_block(_block("git:run", "args: status"))
        _text, released = engine.handle_block(_block("shell:run", "command: echo x"))
    finally:
        engine_module.set_confirm_handler(None)

    assert denied == "denied"
    assert released == "success"
    assert calls == ["shell:run"]


def test_released_task_still_asks_for_confirmation(tmp_path):
    calls = []
    engine_module = _with_confirm(False, calls)
    try:
        engine = _llm_engine(tmp_path, {"llm_denied_tasks": []})
        _text, status = engine.handle_block(_block("shell:run", "command: echo x"))
    finally:
        engine_module.set_confirm_handler(None)

    assert status == "denied"
    assert calls == ["shell:run"]


def test_llm_allowed_tasks_still_wins_in_pack(tmp_path):
    engine = _llm_engine(
        tmp_path, {"llm_allowed_tasks": ["logs:tail"], "llm_denied_tasks": []}
    )

    _text, status = engine.handle_block(_block("shell:run", "command: echo x"))

    assert status == "denied"
