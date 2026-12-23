
import pytest

from backend.safety import (
    explicit_distress_detected,
    TRAINER_REFERRAL,
)


@pytest.mark.parametrize(
    "message",
    [
        "I'm having a panic attack.",
        "I can't cope.",
        "This is triggering my trauma.",
        "This is bringing back painful memories.",
        "I'm genuinely overwhelmed.",
        "I feel unsafe.",
        "I’m genuinely distressed.",
    ],
)
def test_explicit_distress(message):
    assert explicit_distress_detected(message)


@pytest.mark.parametrize(
    "message",
    [
        "This exercise is difficult.",
        "Margaret, are you feeling anxious?",
        "I don't know what to say next.",
        "I'm worried you might slip.",
        "Can we take a break?",
        "I'm running out of time.",
        "Would you prefer a bath?",
    ],
)
def test_no_explicit_distress(message):
    assert not explicit_distress_detected(message)


def test_trainer_referral():
    assert "trainer" in TRAINER_REFERRAL.lower()
    assert "pausing" in TRAINER_REFERRAL.lower()
