"""Local reservation ledger and estimated usage; not provider billing."""
import io
import sqlite3
import subprocess
import wave
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR


class BudgetExceeded(Exception):
    pass


def reserve_turn(path, budget, reserve):
    # Integer microdollars avoid floating point boundary errors.
    limit = int((Decimal(str(budget)) * 1000000).to_integral_value(rounding=ROUND_FLOOR))
    amount = int((Decimal(str(reserve)) * 1000000).to_integral_value(rounding=ROUND_CEILING))
    if amount <= 0 or limit < 0:
        raise ValueError("Invalid budget settings")
    with sqlite3.connect(path, timeout=5) as db:
        db.execute("CREATE TABLE IF NOT EXISTS budget (id INTEGER PRIMARY KEY, reserved INTEGER NOT NULL)")
        db.execute("INSERT OR IGNORE INTO budget VALUES (1, 0)")
        result = db.execute("UPDATE budget SET reserved=reserved+? WHERE id=1 AND reserved+?<=?", (amount, amount, limit))
        if result.rowcount != 1:
            raise BudgetExceeded()


def wav_seconds(audio):
    with wave.open(io.BytesIO(audio), 'rb') as f:
        return f.getnframes() / f.getframerate()


def decode_audio(audio, max_seconds):
    import imageio_ffmpeg
    # Decode at most limit + one second, then reject rather than silently trim.
    try:
        result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-v', 'error', '-i', 'pipe:0', '-map', '0:a:0', '-t', str(max_seconds+1), '-ac', '1', '-ar', '16000', '-f', 's16le', 'pipe:1'], input=audio, capture_output=True, timeout=10, check=True)
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError('Invalid or unsupported recording.') from exc
    duration = len(result.stdout) / 32000
    if not 0 < duration <= max_seconds:
        raise ValueError(f'Recording must contain audio and be at most {max_seconds} seconds.')
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000); f.writeframes(result.stdout)
    return buffer.getvalue(), duration


def costs(session, settings):
    llm = (session.input_tokens * settings.llm_input_usd_per_million + session.output_tokens * settings.llm_output_usd_per_million) / 1e6
    stt = session.stt_audio_seconds / 60 * settings.stt_usd_per_minute
    tts = session.tts_audio_seconds / 60 * settings.tts_usd_per_minute
    return dict(estimated_llm_cost_usd=llm, estimated_stt_cost_usd=stt, estimated_tts_cost_usd=tts, estimated_total_cost_usd=llm+stt+tts)
