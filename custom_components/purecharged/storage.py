from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

STORAGE_VERSION = 2
STORAGE_KEY = "purecharged_session_history"
MAX_STORED_SESSIONS = 5000


class PureChargedSessionStore:
    """Persistent, deduplicated local session history."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store = Store[dict[str, Any]](
            hass, STORAGE_VERSION, f"{STORAGE_KEY}_{entry_id}"
        )
        self.sessions: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if not data:
            return
        sessions = data.get("sessions")
        if isinstance(sessions, dict):
            self.sessions = {
                str(key): value
                for key, value in sessions.items()
                if isinstance(value, dict)
            }

    async def async_merge(self, sessions: list[dict[str, Any]]) -> None:
        changed = False
        for session in sessions:
            session_id = session.get("id")
            if not session_id or not isinstance(session, dict):
                continue
            current = self.sessions.get(session_id)
            if current != session:
                self.sessions[session_id] = session
                changed = True
        if changed:
            if len(self.sessions) > MAX_STORED_SESSIONS:
                ordered = sorted(
                    self.sessions.items(),
                    key=lambda item: item[1].get("startedAt") or item[1].get("createdAt") or "",
                    reverse=True,
                )
                self.sessions = dict(ordered[:MAX_STORED_SESSIONS])
            await self._store.async_save({"sessions": self.sessions})

    def count(self) -> int:
        return len(self.sessions)

    def latest(self) -> dict[str, Any] | None:
        if not self.sessions:
            return None
        return max(
            self.sessions.values(),
            key=lambda item: item.get("startedAt") or item.get("createdAt") or "",
        )
