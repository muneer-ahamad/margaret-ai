
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


Behaviour = Literal[
    "respectful",
    "neutral",
    "rushed",
    "forceful",
]

Consent = Literal[
    "refused",
    "undecided",
    "granted",
]

SessionStatus = Literal[
    "active",
    "completed",
    "escalated",
]


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class TurnAnalysis(BaseModel):
    behaviour: Behaviour
    distress_detected: bool

    acknowledged_concern: bool
    offered_choice: bool
    respected_refusal: bool
    protected_dignity: bool

    addressed_fall_concern: bool
    addressed_cold_concern: bool

    proposed_consent: Consent
    reply: str


class ResidentState(BaseModel):
    trust: int = Field(default=35, ge=0, le=100)
    anxiety: int = Field(default=60, ge=0, le=100)
    reluctance: int = Field(default=80, ge=0, le=100)

    consent: Consent = "refused"

    fall_concern_addressed: bool = False
    cold_concern_addressed: bool = False
    choice_offered: bool = False


class Session(BaseModel):
    session_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    status: SessionStatus = "active"

    state: ResidentState = Field(
        default_factory=ResidentState
    )

    messages: list[Message] = Field(
        default_factory=list
    )

    analyses: list[TurnAnalysis] = Field(
        default_factory=list
    )

    turn_count: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_latency: float = 0.0
    llm_calls: int = 0
    llm_latency: float = 0.0
    safety_escalations: int = 0
    stt_audio_seconds: float = 0.0
    tts_audio_seconds: float = 0.0
    voice_pipeline_seconds: list[float] = Field(default_factory=list)
    reserved_turns: int = 0

class TurnResponse(BaseModel):
    session_id: str
    reply: str
    status: SessionStatus
    out_of_character: bool = False
    turn_count: int
    latency_seconds: float
