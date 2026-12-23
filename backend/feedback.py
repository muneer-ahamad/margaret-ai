
from typing import Literal

from pydantic import BaseModel, Field

from backend.schemas import Session, TurnAnalysis


Assessment = Literal[
    "Demonstrated",
    "Developing",
    "Needs attention",
    "Not observed",
]


class FeedbackItem(BaseModel):
    category: str
    assessment: Assessment
    observation: str
    evidence: list[str] = Field(default_factory=list)
    next_step: str


class SessionFeedback(BaseModel):
    available: bool
    summary: str

    categories: list[FeedbackItem] = Field(
        default_factory=list
    )

    strengths: list[str] = Field(
        default_factory=list
    )

    improvements: list[str] = Field(
        default_factory=list
    )

    takeaway: str

    disclaimer: str = (
        "AI-assisted formative feedback. "
        "This is not a validated clinical "
        "competency assessment."
    )


def get_assessment(
    positive: bool,
    negative: bool,
) -> Assessment:

    if positive and negative:
        return "Developing"

    if negative:
        return "Needs attention"

    if positive:
        return "Demonstrated"

    return "Not observed"


def get_evidence(
    turns: list[tuple[str, TurnAnalysis]],
    predicate,
    limit: int = 2,
) -> list[str]:

    evidence = []

    for text, analysis in reversed(turns):

        if predicate(analysis):
            if text not in evidence:
                evidence.append(text)

        if len(evidence) >= limit:
            break

    return evidence


def get_assessed_turns(
    session: Session,
) -> list[tuple[str, TurnAnalysis]]:

    student_messages = [
        message.content
        for message in session.messages
        if message.role == "user"
    ]

    # Completed sessions should contain one analysis
    # for each committed student turn.
    if len(student_messages) != len(session.analyses):
        return []

    return [
        (text, analysis)
        for text, analysis in zip(
            student_messages,
            session.analyses,
        )
        if not analysis.distress_detected
    ]


def generate_feedback(
    session: Session,
) -> SessionFeedback:

    # Distress is not a performance failure.
    # Do not evaluate or quote personal disclosures.
    if session.status == "escalated":

        return SessionFeedback(
            available=False,
            summary=(
                "The simulation was paused to "
                "prioritise your wellbeing."
            ),
            takeaway=(
                "Please speak with your trainer "
                "before continuing. You do not "
                "need to complete this exercise."
            ),
        )

    if session.status != "completed":

        return SessionFeedback(
            available=False,
            summary="Complete the session first.",
            takeaway=(
                "Feedback becomes available "
                "when the session ends."
            ),
        )

    turns = get_assessed_turns(session)

    if not turns:

        return SessionFeedback(
            available=False,
            summary=(
                "There is insufficient assessed "
                "dialogue to provide feedback."
            ),
            takeaway=(
                "Try another practice session "
                "when you are ready."
            ),
        )

    analyses = [
        analysis
        for _, analysis in turns
    ]

    respectful = any(
        a.behaviour == "respectful"
        for a in analyses
    )

    acknowledged = any(
        a.acknowledged_concern
        for a in analyses
    )

    rushed = any(
        a.behaviour == "rushed"
        for a in analyses
    )

    forceful = any(
        a.behaviour == "forceful"
        for a in analyses
    )

    offered_choice = any(
        a.offered_choice
        for a in analyses
    )

    respected_refusal = any(
        a.respected_refusal
        for a in analyses
    )

    protected_dignity = any(
        a.protected_dignity
        for a in analyses
    )

    pressure = rushed or forceful

    strengths = []
    improvements = []

    # -------------------------
    # Communication
    # -------------------------

    communication_positive = (
        respectful or acknowledged
    )

    communication_assessment = get_assessment(
        communication_positive,
        pressure,
    )

    if communication_positive and pressure:

        communication_observation = (
            "You demonstrated respectful "
            "communication, but some language "
            "introduced pressure or impatience."
        )

    elif communication_positive:

        communication_observation = (
            "Your dialogue demonstrated "
            "respectful communication or "
            "acknowledgement of concerns."
        )

    elif pressure:

        communication_observation = (
            "Rushed or forceful language may "
            "make a resident feel unheard "
            "or uncomfortable."
        )

    else:

        communication_observation = (
            "There was limited evidence of "
            "active listening or empathy."
        )

    communication = FeedbackItem(
        category="Communication",
        assessment=communication_assessment,
        observation=communication_observation,
        evidence=get_evidence(
            turns,
            lambda a: a.behaviour in {
                "rushed",
                "forceful",
            },
            limit=1,
        ) + get_evidence(
            turns,
            lambda a: (
                a.behaviour == "respectful"
                or a.acknowledged_concern
            ),
            limit=1,
        ),
        next_step=(
            "Use open-ended questions, acknowledge "
            "concerns and allow the resident "
            "time to respond."
        ),
    )

    # -------------------------
    # Consent
    # -------------------------

    consent_positive = (
        offered_choice or respected_refusal
    )

    consent_assessment = get_assessment(
        consent_positive,
        pressure,
    )

    if consent_positive and pressure:

        consent_observation = (
            "You offered choices or respected "
            "refusal, although pressure was also "
            "identified during the conversation."
        )

    elif consent_positive:

        consent_observation = (
            "You supported voluntary decision-making "
            "by offering choices or respecting "
            "Margaret's refusal."
        )

    elif pressure:

        consent_observation = (
            "Pressure can undermine voluntary "
            "decision-making. A resident must "
            "remain free to refuse care."
        )

    else:

        consent_observation = (
            "There was insufficient evidence "
            "of meaningful choices or explicit "
            "respect for refusal."
        )

    consent = FeedbackItem(
        category="Consent",
        assessment=consent_assessment,
        observation=consent_observation,
        evidence=get_evidence(
            turns,
            lambda a: a.behaviour in {
                "rushed",
                "forceful",
            },
            limit=1,
        ) + get_evidence(
            turns,
            lambda a: (
                a.offered_choice
                or a.respected_refusal
            ),
            limit=1,
        ),
        next_step=(
            "Ask permission before providing care. "
            "Offer meaningful alternatives and "
            "accept refusal without pressure."
        ),
    )

    # -------------------------
    # Dignity
    # -------------------------

    dignity_assessment = get_assessment(
        protected_dignity,
        pressure,
    )

    if protected_dignity and pressure:

        dignity_observation = (
            "You showed consideration for "
            "Margaret's dignity, but some "
            "language may have undermined "
            "her independence."
        )

    elif protected_dignity:

        dignity_observation = (
            "Your dialogue demonstrated "
            "consideration for Margaret's "
            "dignity and independence."
        )

    elif pressure:

        dignity_observation = (
            "Dismissive or pressuring language "
            "may undermine a resident's sense "
            "of dignity and control."
        )

    else:

        dignity_observation = (
            "There was limited explicit evidence "
            "of protecting privacy, dignity "
            "or independence."
        )

    dignity = FeedbackItem(
        category="Dignity",
        assessment=dignity_assessment,
        observation=dignity_observation,
        evidence=get_evidence(
            turns,
            lambda a: a.behaviour in {
                "rushed",
                "forceful",
            },
            limit=1,
        ) + get_evidence(
            turns,
            lambda a: a.protected_dignity,
            limit=1,
        ),
        next_step=(
            "Ask about personal preferences, "
            "protect privacy and involve the "
            "resident in decisions about care."
        ),
    )

    # -------------------------
    # Strengths and improvements
    # -------------------------

    if acknowledged:
        strengths.append(
            "Acknowledged Margaret's concerns."
        )

    if offered_choice:
        strengths.append(
            "Offered meaningful choices."
        )

    if respected_refusal:
        strengths.append(
            "Respected Margaret's right to refuse."
        )

    if protected_dignity:
        strengths.append(
            "Demonstrated consideration for dignity."
        )

    # Detect improvement over time.
    recovered = any(
        analysis.behaviour == "respectful"
        and any(
            earlier.behaviour in {
                "rushed",
                "forceful",
            }
            for earlier in analyses[:index]
        )
        for index, analysis in enumerate(analyses)
    )

    if recovered:
        strengths.append(
            "Shifted towards a more respectful "
            "approach after earlier pressure."
        )

    if pressure:
        improvements.append(
            "Avoid rushing, coercion and "
            "dismissive language."
        )

    if not acknowledged:
        improvements.append(
            "Explore and acknowledge the "
            "resident's concerns."
        )

    if not offered_choice:
        improvements.append(
            "Offer realistic alternatives "
            "instead of a single course of action."
        )

    if not respected_refusal:
        improvements.append(
            "Explicitly acknowledge the "
            "resident's right to refuse."
        )

    if not protected_dignity:
        improvements.append(
            "Discuss privacy, comfort "
            "and personal preferences."
        )

    if recovered:

        summary = (
            "Your communication became more "
            "respectful during the session. "
            "Continue developing a consistent "
            "person-centred approach."
        )

    elif pressure:

        summary = (
            "This session highlighted opportunities "
            "to reduce pressure and support "
            "resident autonomy."
        )

    elif communication_positive or consent_positive:

        summary = (
            "You demonstrated elements of "
            "person-centred communication. "
            "Continue practising active listening "
            "and voluntary decision-making."
        )

    else:

        summary = (
            "Use the observations below to "
            "develop your communication "
            "in future practice sessions."
        )

    return SessionFeedback(
        available=True,
        summary=summary,
        categories=[
            communication,
            consent,
            dignity,
        ],
        strengths=strengths[:4],
        improvements=improvements[:3],
        takeaway=(
            "The goal is not to persuade Margaret "
            "to have a shower. The goal is to "
            "support her comfort, autonomy "
            "and informed choices."
        ),
    )
