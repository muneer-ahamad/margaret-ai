
import time
from dataclasses import dataclass

from openai import AsyncOpenAI

from backend.config import get_settings
from backend.schemas import ResidentState


settings = get_settings()

client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    timeout=25.0,
    max_retries=0,
)

MAX_AUDIO_BYTES = 5 * 1024 * 1024

SUPPORTED_FORMATS = {
    "wav",
    "mp3",
    "webm",
    "ogg",
    "m4a",
    "mp4",
    "flac",
}


@dataclass
class TranscriptionResult:
    text: str
    latency_seconds: float
    audio_bytes: int


@dataclass
class SpeechResult:
    audio: bytes
    latency_seconds: float
    characters: int
    voice: str
    content_type: str = "audio/wav"


def get_voice_instructions(
    state: ResidentState,
    out_of_character: bool = False,
    behaviour: str = "neutral",
) -> str:

    if out_of_character:
        return (
            "Speak as a neutral training facilitator. "
            "Use a calm, supportive and clear tone. "
            "Do not impersonate Margaret. "
            "Avoid sounding dramatic or alarmed."
        )

    base = (
        "Speak as Margaret, an older British woman. "
        "Use natural conversational British English. "
        "Speak clearly at a measured pace. "
        "Avoid exaggerated frailty, artificial "
        "stuttering or age-related stereotypes. "
    )

    if behaviour == "forceful":
        emotion = (
            "Sound firm and assertive. "
            "Maintain dignity and personal boundaries."
        )

    elif state.anxiety >= 70:
        emotion = (
            "Sound uneasy and guarded, "
            "with subtle hesitation."
        )

    elif state.trust >= 70 and state.anxiety <= 35:
        emotion = (
            "Sound warmer and more relaxed, "
            "while retaining your independence."
        )

    elif state.trust <= 30:
        emotion = (
            "Sound reserved and cautious. "
            "Do not sound aggressive."
        )

    else:
        emotion = (
            "Sound gentle but hesitant. "
            "Express mild concern naturally."
        )

    return base + emotion


async def transcribe_audio(
    audio: bytes,
    filename: str,
) -> TranscriptionResult:

    if not audio:
        raise ValueError("Audio recording is empty.")

    if len(audio) > MAX_AUDIO_BYTES:
        raise ValueError("Audio recording is too large.")

    extension = filename.rsplit(".", 1)[-1].lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported audio format.")

    start = time.perf_counter()

    response = await client.audio.transcriptions.create(
        model=settings.openai_stt_model,
        file=(filename, audio),
        language="en",
    )

    elapsed = time.perf_counter() - start

    text = response.text.strip()

    if not text:
        raise ValueError(
            "No speech detected. Please try again."
        )

    return TranscriptionResult(
        text=text,
        latency_seconds=round(elapsed, 3),
        audio_bytes=len(audio),
    )


async def synthesize_speech(
    text: str,
    state: ResidentState,
    out_of_character: bool = False,
    behaviour: str = "neutral",
) -> SpeechResult:

    text = text.strip()

    if not text:
        raise ValueError("Speech text is empty.")

    if len(text) > 1000:
        raise ValueError("Speech text is too long.")

    instructions = get_voice_instructions(
        state=state,
        out_of_character=out_of_character,
        behaviour=behaviour,
    )

    voice = (
        "alloy"
        if out_of_character
        else settings.openai_tts_voice
    )

    start = time.perf_counter()

    response = await client.audio.speech.create(
        model=settings.openai_tts_model,
        voice=voice,
        input=text,
        instructions=instructions,
        response_format="wav",
    )

    audio = response.content

    elapsed = time.perf_counter() - start

    if not audio:
        raise RuntimeError(
            "Speech generation returned empty audio."
        )

    return SpeechResult(
        audio=audio,
        latency_seconds=round(elapsed, 3),
        characters=len(text),
        voice=voice,
    )
