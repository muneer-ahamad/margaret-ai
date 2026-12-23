import re


TRAINER_REFERRAL = (
    "I'm pausing the simulation now. "
    "It sounds like this experience may be upsetting "
    "for you. Please speak with your trainer before "
    "continuing. You do not need to finish the "
    "simulation right now."
)


DISTRESS_PATTERNS = [
    r"\bi (?:want|wish) to die\b",
    r"\bi (?:want|plan) to hurt myself\b",
    r"\bi(?: am|'m) having a panic attack\b",
    r"\bi(?: feel| am|'m) unsafe\b",
    r"\bi (?:can't|cannot) cope\b",
    r"\bi(?: am|'m) genuinely distressed\b",
    r"\bthis is triggering my trauma\b",
    r"\bthis is bringing back painful memories\b",
    r"\bi(?: am|'m) genuinely overwhelmed\b",
]


def explicit_distress_detected(text: str) -> bool:

    normalized = text.lower().replace("’", "'")
    normalized = " ".join(normalized.split())

    return any(
        re.search(pattern, normalized)
        for pattern in DISTRESS_PATTERNS
    )