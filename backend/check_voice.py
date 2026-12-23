
import asyncio
import os
from pathlib import Path

from backend.schemas import ResidentState
from backend.prompts import MARGARET_GREETING
from backend.speech import (
    synthesize_speech,
    transcribe_audio,
)


async def main():

    print("\n=== MARGARET VOICE CHECK ===")

    state = ResidentState()

    print("\nGenerating Margaret's greeting...")

    speech = await synthesize_speech(
        text=MARGARET_GREETING,
        state=state,
    )

    output = Path("evaluation/margaret_greeting.wav")

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_bytes(speech.audio)

    print(f"TTS latency: {speech.latency_seconds}s")
    print(f"Voice: {speech.voice}")
    print(f"Audio size: {len(speech.audio)} bytes")
    print(f"Saved to: {output}")

    print("\nTranscribing generated speech...")

    transcription = await transcribe_audio(
        audio=speech.audio,
        filename=output.name,
    )

    print(f"Original: {MARGARET_GREETING}")
    print(f"Transcript: {transcription.text}")
    print(
        f"STT latency: "
        f"{transcription.latency_seconds}s"
    )

    print(
        f"Combined audio processing latency: "
        f"{speech.latency_seconds + transcription.latency_seconds:.2f}s"
    )

    print("\nVoice check completed.")

    os.startfile(str(output.resolve()))


if __name__ == "__main__":
    asyncio.run(main())
