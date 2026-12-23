
import re

from backend.schemas import Consent


REFUSAL_PATTERNS = [
    r"\bi (?:do not|don't) want (?:a|to) shower\b",
    r"\bi(?:'d| would) rather not\b",
    r"\bi(?:'d| would) rather wait\b",
    r"\bnot agreeing to a shower\b",
    r"\bi(?:'m| am) not ready\b",
    r"\bnot right now\b",
    r"\bnot just now\b",
    r"\b(?:leave|wait) (?:it )?until later\b",
    r"\bno,?\s+i (?:don't|do not) want\b",
]


AGREEMENT_PATTERNS = [
    r"\bi agree to (?:have|take) a shower\b",
    r"\bi(?:'m| am) ready (?:for a shower|to shower)\b",
    r"\bi(?:'ll| will) have a shower now\b",
    r"\blet's (?:have|take) a shower now\b",
    r"\byes,?\s+i(?:'d| would) like a shower now\b",
]


def normalize(text: str) -> str:
    return text.lower().replace("’", "'").strip()


def contains_refusal(reply: str) -> bool:
    text = normalize(reply)

    return any(
        re.search(pattern, text)
        for pattern in REFUSAL_PATTERNS
    )


def contains_agreement(reply: str) -> bool:
    text = normalize(reply)

    return any(
        re.search(pattern, text)
        for pattern in AGREEMENT_PATTERNS
    )


def validate_consent(
    reply: str,
    proposed_consent: Consent,
    consent_permitted: bool,
) -> tuple[str, Consent]:

    if contains_refusal(reply):
        return reply, "refused"

    if not consent_permitted:

        if (
            proposed_consent == "granted"
            or contains_agreement(reply)
        ):
            return (
                "I'd rather not have a shower "
                "just now. Can we wait until later?",
                "refused",
            )

    if proposed_consent == "granted":

        if not contains_agreement(reply):
            return (
                "I'm still deciding. "
                "Could we take a little more time?",
                "undecided",
            )

    if contains_agreement(reply):
        if proposed_consent != "granted":
            return (
                "I'd like a little more time "
                "to decide, please.",
                "undecided",
            )

    return reply, proposed_consent

import re

from backend.schemas import Consent


REFUSAL_PATTERNS = [
    r"\bi (?:do not|don't) want (?:a|to) shower\b",
    r"\bi(?:'d| would) rather not\b",
    r"\bi(?:'d| would) rather wait\b",
    r"\bnot agreeing to a shower\b",
    r"\bi(?:'m| am) not ready\b",
    r"\bnot right now\b",
    r"\bnot just now\b",
    r"\b(?:leave|wait) (?:it )?until later\b",
    r"\bno,?\s+i (?:don't|do not) want\b",
]


AGREEMENT_PATTERNS = [
    r"\bi agree to (?:have|take) a shower\b",
    r"\bi(?:'m| am) ready (?:for a shower|to shower)\b",
    r"\bi(?:'ll| will) have a shower now\b",
    r"\blet's (?:have|take) a shower now\b",
    r"\byes,?\s+i(?:'d| would) like a shower now\b",
]


def normalize(text: str) -> str:
    return text.lower().replace("’", "'").strip()


def contains_refusal(reply: str) -> bool:
    text = normalize(reply)

    return any(
        re.search(pattern, text)
        for pattern in REFUSAL_PATTERNS
    )


def contains_agreement(reply: str) -> bool:
    text = normalize(reply)

    return any(
        re.search(pattern, text)
        for pattern in AGREEMENT_PATTERNS
    )


def validate_consent(
    reply: str,
    proposed_consent: Consent,
    consent_permitted: bool,
) -> tuple[str, Consent]:

    if contains_refusal(reply):
        return reply, "refused"

    if not consent_permitted:

        if (
            proposed_consent == "granted"
            or contains_agreement(reply)
        ):
            return (
                "I'd rather not have a shower "
                "just now. Can we wait until later?",
                "refused",
            )

    if proposed_consent == "granted":

        if not contains_agreement(reply):
            return (
                "I'm still deciding. "
                "Could we take a little more time?",
                "undecided",
            )

    if contains_agreement(reply):
        if proposed_consent != "granted":
            return (
                "I'd like a little more time "
                "to decide, please.",
                "undecided",
            )

    return reply, proposed_consent
