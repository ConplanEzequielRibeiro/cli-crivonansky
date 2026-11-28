"""``intent_fn`` pode receber o ``config`` (T01): funções de um parâmetro seguem iguais."""

from commands.complements.harness_core.contract import CommandBlock
from commands.complements.harness_core.policy import _call_intent_fn, check_policy
from commands.complements.harness_core.task_types import TaskSpec


def _block(params=None, intent=None):
    return CommandBlock(raw="", id="c-1", task="t", intent=intent, params=params or {})


def _spec(intent_fn, intent="write"):
    return TaskSpec(
        name="t",
        intent=intent,
        description="",
        required=[],
        optional=[],
        handler=lambda ctx, params: None,
        intent_fn=intent_fn,
    )


def test_one_parameter_intent_fn_keeps_working():
    spec = _spec(lambda params: "read")

    decision, _ = check_policy(_block(), spec, {}, True, False, False)

    assert decision == "allow"


def test_two_parameter_intent_fn_receives_config():
    seen = {}

    def intent_fn(params, config):
        seen["config"] = config
        return "read" if config.get("liberado") else "write"

    config = {"liberado": True}
    decision, _ = check_policy(_block(), _spec(intent_fn), config, True, False, False)

    assert decision == "allow"
    assert seen["config"] is config


def test_two_parameter_intent_fn_can_require_confirmation():
    spec = _spec(lambda params, config: "write", intent="read")

    decision, _ = check_policy(_block(), spec, {}, True, False, False)

    assert decision == "confirm"


def test_block_can_raise_but_never_lower_the_intent():
    spec = _spec(lambda params, config: "read", intent="read")

    decision, _ = check_policy(_block(intent="write"), spec, {}, True, False, False)

    assert decision == "confirm"


def test_call_intent_fn_accepts_callable_objects():
    class Noisy:
        def __call__(self, params):
            return "read"

    assert _call_intent_fn(Noisy(), {}, {}) == "read"
