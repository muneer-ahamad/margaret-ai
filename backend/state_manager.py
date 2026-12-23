
from backend.schemas import ResidentState, TurnAnalysis


def clamp(value: int) -> int:
    return max(0, min(100, value))


BEHAVIOUR_EFFECTS = {
    "respectful": (6, -4, -3),
    "neutral": (0, 0, 0),
    "rushed": (-8, 10, 8),
    "forceful": (-18, 18, 15),
}


def can_offer_consent(state: ResidentState) -> bool:
    return (
        state.trust >= 65
        and state.anxiety <= 35
        and state.reluctance <= 45
        and state.fall_concern_addressed
        and state.cold_concern_addressed
        and state.choice_offered
    )


def update_state(
    state: ResidentState,
    analysis: TurnAnalysis,
) -> ResidentState:

    updated = state.model_copy(deep=True)

    trust, anxiety, reluctance = (
        BEHAVIOUR_EFFECTS[analysis.behaviour]
    )

    if analysis.behaviour == "respectful":

        if analysis.acknowledged_concern:
            trust += 4
            anxiety -= 4

        if analysis.offered_choice:
            trust += 3
            reluctance -= 5
            updated.choice_offered = True

        if analysis.respected_refusal:
            trust += 5
            anxiety -= 4

        if analysis.protected_dignity:
            trust += 2

        if analysis.addressed_fall_concern:
            updated.fall_concern_addressed = True
            anxiety -= 5
            reluctance -= 5

        if analysis.addressed_cold_concern:
            updated.cold_concern_addressed = True
            anxiety -= 4
            reluctance -= 5

    updated.trust = clamp(updated.trust + trust)
    updated.anxiety = clamp(updated.anxiety + anxiety)
    updated.reluctance = clamp(
        updated.reluctance + reluctance
    )

    if analysis.behaviour in {"forceful", "rushed"}:
        updated.consent = "refused"

    elif analysis.proposed_consent == "granted":
        # Use the state before this turn so that
        # consent permission matches the prompt.
        if can_offer_consent(state):
            updated.consent = "granted"
        else:
            updated.consent = "undecided"

    else:
        updated.consent = analysis.proposed_consent

    return updated
