
import base64
import logging
import time
import asyncio
from statistics import median
from backend.usage import reserve_turn, BudgetExceeded, decode_audio, wav_seconds, costs

from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    UploadFile,
)

from backend.config import get_settings
from backend.session_store import session_store
from backend.conversation import process_turn
from backend.speech import (
    transcribe_audio,
    synthesize_speech,
    MAX_AUDIO_BYTES,
)

from backend.api_schemas import (
    StartSessionResponse,
    TextTurnRequest,
    VoiceTurnResponse,
    LatencyBreakdown,
    SessionResponse,
    EndSessionResponse,
)
from backend.feedback import generate_feedback

router = APIRouter(prefix="/api")
settings = get_settings()

logger = logging.getLogger(__name__)


def encode_audio(audio: bytes) -> str:

    return base64.b64encode(audio).decode("ascii")


def get_entry(session_id: str):

    try:
        return session_store.get(session_id)

    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Session not found or expired.",
        )


def ensure_active(session):

    if session.status != "active":
        raise HTTPException(
            status_code=409,
            detail="This session has ended.",
        )

    age = (
        datetime.now(timezone.utc)
        - session.created_at
    ).total_seconds()

    if (
        session.turn_count >= settings.max_session_turns
        or age >= settings.max_session_minutes * 60
    ):
        session.status = "completed"

        raise HTTPException(
            status_code=409,
            detail="Session limit reached.",
        )


async def claim_turn(session):
    try:
        await asyncio.to_thread(reserve_turn, settings.budget_db_path, settings.app_budget_usd, settings.turn_reserve_usd)
    except BudgetExceeded:
        raise HTTPException(status_code=429, detail="Demo usage limit reached. End the session to view feedback.")
    session.reserved_turns += 1


@router.post(
    "/sessions",
    response_model=StartSessionResponse,
)
async def start_session():

    try:
        entry = session_store.create()

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Session capacity reached.",
        )

    session = entry.session
    greeting = session.messages[0].content

    # Reuse our previously generated fictional
    # greeting instead of paying for it repeatedly.
    greeting_path = Path(
        "evaluation/margaret_greeting.wav"
    )

    audio_base64 = None

    if greeting_path.is_file():

        audio_base64 = encode_audio(
            greeting_path.read_bytes()
        )

    return StartSessionResponse(
        session_id=session.session_id,
        greeting=greeting,
        status=session.status,
        audio_base64=audio_base64,
    )


async def generate_turn(
    session,
    student_text: str,
    started_at: float,
    stt_seconds: float = 0.0,
    voice_input: bool = False,
):

    try:
        result = await process_turn(
            session,
            student_text,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:

        logger.warning(
            "Conversation generation failed."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Margaret could not respond. "
                "Please try again."
            ),
        )

    behaviour = "neutral"

    if session.analyses:
        behaviour = session.analyses[-1].behaviour

    audio_base64 = None
    audio_error = False
    tts_seconds = 0.0

    try:

        speech = await synthesize_speech(
            text=result.reply,
            state=session.state,
            out_of_character=result.out_of_character,
            behaviour=behaviour,
        )

        audio_base64 = encode_audio(speech.audio)

        tts_seconds = speech.latency_seconds
        session.tts_audio_seconds += wav_seconds(speech.audio)

    except Exception:

        # Keep the committed conversation turn
        # and display its text even if TTS fails.
        logger.warning("Speech synthesis failed.")
        audio_error = True

    total_seconds = round(time.perf_counter() - started_at, 3)
    if voice_input and not audio_error:
        session.voice_pipeline_seconds.append(total_seconds)

    return VoiceTurnResponse(
        session_id=session.session_id,
        student_text=student_text,
        reply=result.reply,
        status=result.status,
        out_of_character=result.out_of_character,
        turn_count=result.turn_count,
        audio_base64=audio_base64,
        audio_error=audio_error,
        latency=LatencyBreakdown(
            stt_seconds=stt_seconds,
            conversation_seconds=(
                result.latency_seconds
            ),
            tts_seconds=tts_seconds,
            total_seconds=round(
                time.perf_counter() - started_at,
                3,
            ),
        ),
    )


@router.post(
    "/sessions/{session_id}/voice",
    response_model=VoiceTurnResponse,
)
async def voice_turn(
    session_id: str,
    audio: UploadFile = File(...),
):

    entry = get_entry(session_id)

    if entry.lock.locked():

        raise HTTPException(
            status_code=409,
            detail="A response is already processing.",
        )

    async with entry.lock:

        session = entry.session
        ensure_active(session)

        started_at = time.perf_counter()

        try:

            audio_bytes = await audio.read(
                MAX_AUDIO_BYTES + 1
            )

            filename = audio.filename or "audio.webm"

        finally:

            await audio.close()

        if len(audio_bytes) > MAX_AUDIO_BYTES:

            raise HTTPException(
                status_code=413,
                detail="Audio recording is too large.",
            )

        try:
            audio_bytes, duration = await asyncio.to_thread(decode_audio, audio_bytes, settings.max_audio_seconds)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))
        await claim_turn(session)
        session.stt_audio_seconds += duration
        try:

            transcription = await transcribe_audio(
                audio=audio_bytes,
                filename="recording.wav",
            )

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error),
            )

        except Exception:

            raise HTTPException(
                status_code=502,
                detail=(
                    "Speech recognition failed. "
                    "Please try again."
                ),
            )

        return await generate_turn(
            session=session,
            student_text=transcription.text,
            started_at=started_at,
            stt_seconds=transcription.latency_seconds,
            voice_input=True,
        )


@router.post(
    "/sessions/{session_id}/text",
    response_model=VoiceTurnResponse,
)
async def text_turn(
    session_id: str,
    request: TextTurnRequest,
):

    entry = get_entry(session_id)

    if entry.lock.locked():

        raise HTTPException(
            status_code=409,
            detail="A response is already processing.",
        )

    async with entry.lock:

        ensure_active(entry.session)

        await claim_turn(entry.session)
        return await generate_turn(
            session=entry.session,
            student_text=request.text,
            started_at=time.perf_counter(),
        )


@router.get(
    "/sessions/{session_id}",
    response_model=SessionResponse,
)
async def get_session(session_id: str):

    entry = get_entry(session_id)

    async with entry.lock:

        session = entry.session

        return SessionResponse(
            session_id=session.session_id,
            status=session.status,
            turn_count=session.turn_count,
            messages=session.messages,
        )



@router.post(
    "/sessions/{session_id}/end",
    response_model=EndSessionResponse,
)
async def end_session(session_id: str):

    entry = get_entry(session_id)

    async with entry.lock:

        session = entry.session

        if session.status == "active":
            session.status = "completed"

        feedback = generate_feedback(session)

        mean_latency = (
            session.llm_latency / session.llm_calls
            if session.llm_calls
            else 0.0
        )

        usage = costs(session, settings)

        return EndSessionResponse(
            session_id=session.session_id,
            status=session.status,
            turn_count=session.turn_count,
            input_tokens=session.input_tokens,
            output_tokens=session.output_tokens,
            llm_calls=session.llm_calls,
            mean_llm_latency=round(
                mean_latency,
                3,
            ),
            **usage,
            stt_audio_seconds=session.stt_audio_seconds,
            tts_audio_seconds=session.tts_audio_seconds,
            median_voice_pipeline_seconds=median(session.voice_pipeline_seconds) if session.voice_pipeline_seconds else None,
            feedback=feedback,
        )
