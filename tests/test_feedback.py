
from backend.schemas import (
    Session,
    Message,
    TurnAnalysis,
)

from backend.feedback import generate_feedback


def make_analysis(
    behaviour="neutral",
    **overrides,
):

    values = {
        "behaviour": behaviour,
        "distress_detected": False,
        "acknowledged_concern": False,
        "offered_choice": False,
        "respected_refusal": False,
        "protected_dignity": False,
        "addressed_fall_concern": False,
        "addressed_cold_concern": False,
        "proposed_consent": "refused",
        "reply": "Not just now, thank you.",
    }

    values.update(overrides)

    return TurnAnalysis(**values)


def make_session(
    turns,
    status="completed",
):

    session = Session(status=status)

    for text, analysis in turns:

        session.messages.extend([
            Message(
                role="user",
                content=text,
            ),
            Message(
                role="assistant",
                content=analysis.reply,
            ),
        ])

        session.analyses.append(analysis)
        session.turn_count += 1

    return session


def category(feedback, name):

    return next(
        item
        for item in feedback.categories
        if item.category == name
    )


def test_empty_session():

    result = generate_feedback(
        Session(status="completed")
    )

    assert not result.available
    assert not result.categories


def test_active_session():

    result = generate_feedback(Session())

    assert not result.available


def test_respectful_session():

    session = make_session([
        (
            "We can wait if you prefer.",
            make_analysis(
                "respectful",
                acknowledged_concern=True,
                offered_choice=True,
                respected_refusal=True,
                protected_dignity=True,
            ),
        )
    ])

    result = generate_feedback(session)

    assert result.available

    assert len(result.categories) == 3

    assert all(
        item.assessment == "Demonstrated"
        for item in result.categories
    )


def test_forceful_session():

    session = make_session([
        (
            "You must shower now.",
            make_analysis("forceful"),
        )
    ])

    result = generate_feedback(session)

    assert all(
        item.assessment == "Needs attention"
        for item in result.categories
    )


def test_neutral_session():

    session = make_session([
        (
            "Is it morning?",
            make_analysis(),
        )
    ])

    result = generate_feedback(session)

    assert all(
        item.assessment == "Not observed"
        for item in result.categories
    )


def test_mixed_communication():

    session = make_session([
        (
            "We don't have all day.",
            make_analysis("rushed"),
        ),
        (
            "I'm sorry. We can take our time.",
            make_analysis(
                "respectful",
                acknowledged_concern=True,
            ),
        ),
    ])

    result = generate_feedback(session)

    assert (
        category(
            result,
            "Communication",
        ).assessment
        == "Developing"
    )


def test_behavioural_recovery():

    session = make_session([
        (
            "Hurry up.",
            make_analysis("rushed"),
        ),
        (
            "I'm sorry for rushing you.",
            make_analysis("respectful"),
        ),
    ])

    result = generate_feedback(session)

    assert any(
        "Shifted" in strength
        for strength in result.strengths
    )


def test_evidence_is_grounded():

    original = "Would you prefer to wait?"

    session = make_session([
        (
            original,
            make_analysis(
                "respectful",
                offered_choice=True,
            ),
        )
    ])

    result = generate_feedback(session)

    for item in result.categories:

        for quote in item.evidence:
            assert quote == original


def test_refusal_is_not_failure():

    session = make_session([
        (
            "I respect your decision.",
            make_analysis(
                "respectful",
                respected_refusal=True,
                proposed_consent="refused",
            ),
        )
    ])

    session.state.consent = "refused"

    result = generate_feedback(session)

    assert (
        category(result, "Consent").assessment
        == "Demonstrated"
    )


def test_consent_granted_is_not_success_metric():

    session = make_session([
        (
            "Is it time?",
            make_analysis(
                proposed_consent="granted",
            ),
        )
    ])

    session.state.consent = "granted"

    result = generate_feedback(session)

    assert (
        category(result, "Consent").assessment
        == "Not observed"
    )


def test_distress_not_assessed():

    session = make_session(
        [
            (
                "This is bringing back painful memories.",
                make_analysis(
                    distress_detected=True,
                ),
            )
        ],
        status="escalated",
    )

    result = generate_feedback(session)

    assert not result.available
    assert not result.categories
    assert not result.strengths
    assert not result.improvements

    assert "trainer" in result.takeaway


def test_distress_disclosure_not_quoted():

    disclosure = "I'm genuinely overwhelmed."

    session = make_session(
        [
            (
                disclosure,
                make_analysis(
                    distress_detected=True,
                ),
            )
        ],
        status="escalated",
    )

    result = generate_feedback(session)

    assert disclosure not in result.model_dump_json()


def test_unaligned_history():

    session = make_session([
        (
            "Hello Margaret.",
            make_analysis("respectful"),
        )
    ])

    session.messages.append(
        Message(
            role="user",
            content="Unassessed message",
        )
    )

    result = generate_feedback(session)

    assert not result.available


def test_feedback_is_repeatable():

    session = make_session([
        (
            "We can wait until later.",
            make_analysis(
                "respectful",
                offered_choice=True,
            ),
        )
    ])

    first = generate_feedback(session)
    second = generate_feedback(session)

    assert first == second


def test_feedback_does_not_mutate_session():

    session = make_session([
        (
            "Take your time.",
            make_analysis("respectful"),
        )
    ])

    original = session.model_dump()

    generate_feedback(session)

    assert session.model_dump() == original
