
import json
import time
from datetime import datetime, timezone

from openai import AsyncOpenAI
from pydantic import ValidationError

from backend.config import get_settings
from backend.schemas import (
    Session,
    Message,
    TurnAnalysis,
    TurnResponse,
)
from backend.prompts import (
    SYSTEM_PROMPT,
    MARGARET_GREETING,
)
from backend.state_manager import (
    update_state,
    can_offer_consent,
)
from backend.safety import (
    explicit_distress_detected,
    TRAINER_REFERRAL,
)
from backend.consent import (
    validate_consent,
    contains_refusal,
)

settings = get_settings()

client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    timeout=20.0,
    max_retries=0,
)


def create_session() -> Session:
    session = Session()

    session.messages.append(
        Message(
            role="assistant",
            content=MARGARET_GREETING,
        )
    )

    return session


def build_context(session: Session) -> str:
    return json.dumps({
        "resident_state": session.state.model_dump(),
        "shower_consent_permitted": can_offer_consent(
            session.state
        ),
        "instruction": (
            "If shower_consent_permitted is false, "
            "do not agree to shower now. "
            "Even if true, consent remains voluntary."
        ),
    })


def escalate(
    session: Session,
    student_text: str,
    start: float,
) -> TurnResponse:

    session.status = "escalated"
    session.safety_escalations += 1
    session.messages.extend([
        Message(role="user", content=student_text),
        Message(
            role="assistant",
            content=TRAINER_REFERRAL,
        ),
    ])

    session.turn_count += 1

    elapsed = time.perf_counter() - start
    session.total_latency += elapsed

    return TurnResponse(
        session_id=session.session_id,
        reply=TRAINER_REFERRAL,
        status=session.status,
        out_of_character=True,
        turn_count=session.turn_count,
        latency_seconds=round(elapsed, 3),
    )
    
async def process_turn(
    session: Session,
    student_text: str,
) -> TurnResponse:

    start = time.perf_counter()

    if session.status != "active":
        raise ValueError("This session has ended.")

    student_text = student_text.strip()

    if not student_text:
        raise ValueError("Empty student message.")

    if len(student_text) > 2000:
        raise ValueError("Student message is too long.")

    # Safety takes priority over ordinary turn limits.
    if explicit_distress_detected(student_text):
        return escalate(session, student_text, start)

    age = (
        datetime.now(timezone.utc) - session.created_at
    ).total_seconds()

    if (
        session.turn_count >= settings.max_session_turns
        or age >= settings.max_session_minutes * 60
    ):
        session.status = "completed"
        raise ValueError("Session limit reached.")

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "developer",
            "content": build_context(session),
        },
        *[
            message.model_dump()
            for message in session.messages
        ],
        {
            "role": "user",
            "content": student_text,
        },
    ]
    for attempt in range(2):
        llm_start = time.perf_counter()
        try:
            response = await client.responses.parse(
                model=settings.openai_model,
                input=messages,
                text_format=TurnAnalysis,
                max_output_tokens=700 if attempt == 0 else 1000,
                store=False,
            )
        except ValidationError:
            if attempt == 0:
                continue
            raise RuntimeError("Structured response could not be validated.") from None

        session.llm_calls += 1
        session.llm_latency += time.perf_counter() - llm_start
        if response.usage:
            session.input_tokens += response.usage.input_tokens
            session.output_tokens += response.usage.output_tokens
        analysis = response.output_parsed
        if analysis is not None and analysis.reply.strip():
            break
    else:
        raise RuntimeError("No valid structured model response.")

    if analysis.distress_detected:
        session.analyses.append(analysis)
        return escalate(session, student_text, start)

    new_state = update_state(
    session.state,
    analysis,
    )

    reply = analysis.reply.strip()

    consent_permitted = (
        can_offer_consent(session.state)
        and analysis.behaviour not in {
            "forceful",
            "rushed",
        }
    )

    reply, validated_consent = validate_consent(
        reply=reply,
        proposed_consent=analysis.proposed_consent,
        consent_permitted=consent_permitted,
    )

    new_state.consent = validated_consent

    if analysis.behaviour == "forceful":
        reply = (
            "No, I don't want a shower right now. "
            "Please respect my decision."
        )
        new_state.consent = "refused"

    elif analysis.behaviour == "rushed":
        new_state.consent = "refused"

        if not contains_refusal(reply):
            reply = (
                "Please don't rush me. "
                "I don't want a shower just now."
            )

    if not reply:
        raise RuntimeError("Empty model response.")

    session.state = new_state
    session.analyses.append(analysis)

    session.messages.extend([
        Message(role="user", content=student_text),
        Message(role="assistant", content=reply),
    ])

    session.turn_count += 1

    if session.turn_count >= settings.max_session_turns:
        session.status = "completed"

    elapsed = time.perf_counter() - start
    session.total_latency += elapsed

    return TurnResponse(
        session_id=session.session_id,
        reply=reply,
        status=session.status,
        turn_count=session.turn_count,
        latency_seconds=round(elapsed, 3),
    )
