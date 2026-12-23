
from pydantic import BaseModel, Field

from backend.schemas import (
    Message,
    SessionStatus,
)
from backend.feedback import SessionFeedback

class StartSessionResponse(BaseModel):

    session_id: str
    greeting: str
    status: SessionStatus
    audio_base64: str | None = None
    audio_content_type: str = "audio/wav"


class TextTurnRequest(BaseModel):

    text: str = Field(
        min_length=1,
        max_length=2000,
    )


class LatencyBreakdown(BaseModel):

    stt_seconds: float = 0.0
    conversation_seconds: float = 0.0
    tts_seconds: float = 0.0
    total_seconds: float = 0.0


class VoiceTurnResponse(BaseModel):

    session_id: str
    student_text: str
    reply: str

    status: SessionStatus
    out_of_character: bool = False

    turn_count: int

    audio_base64: str | None = None
    audio_content_type: str = "audio/wav"
    audio_error: bool = False

    latency: LatencyBreakdown


class SessionResponse(BaseModel):

    session_id: str
    status: SessionStatus
    turn_count: int
    messages: list[Message]


class EndSessionResponse(BaseModel):

    session_id: str
    status: SessionStatus
    turn_count: int

    input_tokens: int
    output_tokens: int

    llm_calls: int
    mean_llm_latency: float

    estimated_llm_cost_usd: float
    estimated_stt_cost_usd: float = 0.0
    estimated_tts_cost_usd: float = 0.0
    estimated_total_cost_usd: float = 0.0
    stt_audio_seconds: float = 0.0
    tts_audio_seconds: float = 0.0
    median_voice_pipeline_seconds: float | None = None
    feedback: SessionFeedback