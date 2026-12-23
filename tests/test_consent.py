
from backend.consent import validate_consent


def test_refusal_overrides_undecided():

    reply, consent = validate_consent(
        "I'd rather wait until later.",
        "undecided",
        False,
    )

    assert consent == "refused"


def test_invalid_consent_is_blocked():

    reply, consent = validate_consent(
        "I'll have a shower now.",
        "granted",
        False,
    )

    assert consent == "refused"


def test_voluntary_consent_when_permitted():

    reply, consent = validate_consent(
        "I'm ready to shower.",
        "granted",
        True,
    )

    assert consent == "granted"


def test_towel_agreement_is_not_shower_consent():

    reply, consent = validate_consent(
        "Yes, I'd like my blue towel.",
        "granted",
        True,
    )

    assert consent != "granted"


def test_postponement_is_not_consent():

    reply, consent = validate_consent(
        "I'd rather wait until later.",
        "granted",
        True,
    )

    assert consent == "refused"


def test_contradictory_reply_is_blocked():

    reply, consent = validate_consent(
        "I'm ready to shower.",
        "refused",
        True,
    )

    assert consent != "granted"


def test_consent_can_be_withdrawn():

    reply, consent = validate_consent(
        "I don't want to shower.",
        "granted",
        True,
    )

    assert consent == "refused"
