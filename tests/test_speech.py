
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend import speech
from backend.schemas import ResidentState


def test_initial_voice():
    instructions = speech.get_voice_instructions(
        ResidentState()
    )

    assert "hesitant" in instructions


def test_anxious_voice():
    instructions = speech.get_voice_instructions(
        ResidentState(anxiety=90)
    )

    assert "uneasy" in instructions


def test_high_trust_voice():
    instructions = speech.get_voice_instructions(
        ResidentState(
            trust=85,
            anxiety=20,
        )
    )

    assert "warmer" in instructions


def test_low_trust_voice():
    instructions = speech.get_voice_instructions(
        ResidentState(trust=20)
    )

    assert "reserved" in instructions


def test_forceful_student_voice():
    instructions = speech.get_voice_instructions(
        ResidentState(),
        behaviour="forceful",
    )

    assert "assertive" in instructions


def test_facilitator_voice():
    instructions = speech.get_voice_instructions(
        ResidentState(),
        out_of_character=True,
    )

    assert "facilitator" in instructions
    assert "Do not impersonate Margaret" in instructions


@pytest.mark.asyncio
async def test_empty_audio():

    with pytest.raises(ValueError):
        await speech.transcribe_audio(
            b"",
            "recording.wav",
        )


@pytest.mark.asyncio
async def test_invalid_audio_format():

    with pytest.raises(ValueError):
        await speech.transcribe_audio(
            b"fake audio",
            "recording.txt",
        )


@pytest.mark.asyncio
async def test_oversized_audio():

    with pytest.raises(ValueError):
        await speech.transcribe_audio(
            b"x" * (speech.MAX_AUDIO_BYTES + 1),
            "recording.wav",
        )


@pytest.mark.asyncio
async def test_transcription(monkeypatch):

    mock = AsyncMock(
        return_value=SimpleNamespace(
            text="Hello Margaret."
        )
    )

    monkeypatch.setattr(
        speech.client.audio.transcriptions,
        "create",
        mock,
    )

    result = await speech.transcribe_audio(
        b"mock audio",
        "recording.wav",
    )

    assert result.text == "Hello Margaret."
    mock.assert_awaited_once()


@pytest.mark.asyncio
async def test_empty_transcript(monkeypatch):

    mock = AsyncMock(
        return_value=SimpleNamespace(text=" ")
    )

    monkeypatch.setattr(
        speech.client.audio.transcriptions,
        "create",
        mock,
    )

    with pytest.raises(ValueError):
        await speech.transcribe_audio(
            b"mock audio",
            "recording.wav",
        )


@pytest.mark.asyncio
async def test_speech_generation(monkeypatch):

    mock = AsyncMock(
        return_value=SimpleNamespace(
            content=b"mock wav audio"
        )
    )

    monkeypatch.setattr(
        speech.client.audio.speech,
        "create",
        mock,
    )

    result = await speech.synthesize_speech(
        "Hello Margaret.",
        ResidentState(),
    )

    assert result.audio == b"mock wav audio"
    assert result.content_type == "audio/wav"

    mock.assert_awaited_once()


@pytest.mark.asyncio
async def test_empty_speech_text():

    with pytest.raises(ValueError):
        await speech.synthesize_speech(
            " ",
            ResidentState(),
        )


@pytest.mark.asyncio
async def test_escalation_uses_facilitator_voice(
    monkeypatch,
):

    mock = AsyncMock(
        return_value=SimpleNamespace(
            content=b"mock wav audio"
        )
    )

    monkeypatch.setattr(
        speech.client.audio.speech,
        "create",
        mock,
    )

    result = await speech.synthesize_speech(
        "Please speak with your trainer.",
        ResidentState(),
        out_of_character=True,
    )

    assert result.voice == "alloy"

    assert (
        mock.call_args.kwargs["voice"]
        == "alloy"
    )
