
import asyncio
import time
from dataclasses import dataclass, field

from backend.config import get_settings
from backend.schemas import Session
from backend.conversation import create_session


settings = get_settings()

MAX_SESSIONS = 20


@dataclass
class SessionEntry:
    session: Session
    last_accessed: float = field(
        default_factory=time.monotonic
    )
    lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )


class SessionStore:

    def __init__(self):
        self.sessions: dict[str, SessionEntry] = {}

    def cleanup(self):

        now = time.monotonic()

        expired = [
            session_id
            for session_id, entry in self.sessions.items()
            if not entry.lock.locked()
            and now - entry.last_accessed
            > settings.session_ttl_seconds
        ]

        for session_id in expired:
            del self.sessions[session_id]

    def create(self) -> SessionEntry:

        self.cleanup()

        if len(self.sessions) >= MAX_SESSIONS:
            raise RuntimeError(
                "Maximum active sessions reached."
            )

        session = create_session()

        entry = SessionEntry(session=session)

        self.sessions[session.session_id] = entry

        return entry

    def get(self, session_id: str) -> SessionEntry:

        self.cleanup()

        entry = self.sessions.get(session_id)

        if entry is None:
            raise KeyError(
                "Session not found or expired."
            )

        entry.last_accessed = time.monotonic()

        return entry


session_store = SessionStore()
