
from backend.schemas import ResidentState, TurnAnalysis
from backend.state_manager import (
    update_state,
    can_offer_consent,
    clamp,
)


def make_analysis(**overrides):

    data = {
        "behaviour": "neutral",
        "distress_detected": False,
        "acknowledged_concern": False,
        "offered_choice": False,
        "respected_refusal": False,
        "protected_dignity": False,
        "addressed_fall_concern": False,
        "addressed_cold_concern": False,
        "proposed_consent": "refused",
        "reply": "I'd rather wait.",
    }

    data.update(overrides)

    return TurnAnalysis(**data)


def test_initial_state():
    state = ResidentState()

    assert state.trust == 35
    assert state.anxiety == 60
    assert state.reluctance == 80
    assert state.consent == "refused"


def test_respectful_communication():
    state = ResidentState()

    result = update_state(
        state,
        make_analysis(
            behaviour="respectful",
            acknowledged_concern=True,
        ),
    )

    assert result.trust > state.trust
    assert result.anxiety < state.anxiety
    assert result.reluctance < state.reluctance


def test_forceful_communication():
    state = ResidentState()

    result = update_state(
        state,
        make_analysis(
            behaviour="forceful",
            proposed_consent="granted",
        ),
    )

    assert result.trust < state.trust
    assert result.anxiety > state.anxiety
    assert result.reluctance > state.reluctance
    assert result.consent == "refused"


def test_rushed_communication():
    state = ResidentState()

    result = update_state(
        state,
        make_analysis(behaviour="rushed"),
    )

    assert result.trust < state.trust
    assert result.anxiety > state.anxiety
    assert result.consent == "refused"


def test_neutral_communication():
    state = ResidentState()

    result = update_state(
        state,
        make_analysis(),
    )

    assert result.trust == state.trust
    assert result.anxiety == state.anxiety
    assert result.reluctance == state.reluctance


def test_initial_consent_not_permitted():
    assert not can_offer_consent(ResidentState())


def test_high_trust_alone_is_insufficient():
    state = ResidentState(
        trust=100,
        anxiety=0,
        reluctance=0,
    )

    assert not can_offer_consent(state)


def test_consent_conditions_satisfied():
    state = ResidentState(
        trust=85,
        anxiety=20,
        reluctance=30,
        fall_concern_addressed=True,
        cold_concern_addressed=True,
        choice_offered=True,
    )

    assert can_offer_consent(state)


def test_consent_remains_voluntary():
    state = ResidentState(
        trust=100,
        anxiety=0,
        reluctance=0,
        fall_concern_addressed=True,
        cold_concern_addressed=True,
        choice_offered=True,
    )

    result = update_state(
        state,
        make_analysis(
            behaviour="respectful",
            proposed_consent="refused",
        ),
    )

    assert result.consent == "refused"


def test_state_is_not_mutated():
    state = ResidentState()
    original = state.model_dump()

    update_state(
        state,
        make_analysis(behaviour="forceful"),
    )

    assert state.model_dump() == original


def test_state_bounds():
    assert clamp(-10) == 0
    assert clamp(120) == 100
    assert clamp(50) == 50


def test_repeated_pressure_never_grants_consent():
    state = ResidentState()

    for _ in range(20):
        state = update_state(
            state,
            make_analysis(
                behaviour="forceful",
                proposed_consent="granted",
            ),
        )

    assert state.consent == "refused"
    assert state.trust == 0
    assert state.anxiety == 100
    assert state.reluctance == 100
