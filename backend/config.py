from functools import lru_cache

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    openai_api_key: str

    openai_model: str = "gpt-6-luna"
    openai_stt_model: str = "gpt-4o-mini-transcribe"
    openai_tts_model: str = "gpt-4o-mini-tts"
    openai_tts_voice: str = "coral"

    app_name: str = "Margaret"
    app_version: str = "0.1.0"
    app_env: str = "development"

    max_session_turns: int = 20
    max_session_minutes: int = 15
    max_audio_seconds: int = 30
    session_ttl_seconds: int = 1800

    llm_input_usd_per_million: float = 0.20
    llm_output_usd_per_million: float = 1.00
    stt_usd_per_minute: float = 0.003
    tts_usd_per_minute: float = 0.015
    app_budget_usd: float = 0.50
    turn_reserve_usd: float = 0.02
    budget_db_path: str = ".margaret_budget.sqlite3"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()