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


class PureChargedDayBaseline:
    """Remembers the usage at the start of the day, so "today" can be calculated.

    PureCharged reports billed usage for the running month. The value for today is
    the current usage minus the last value seen before midnight. A month rollover
    (the usage drops back) is handled as a reset.
    """

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store = Store[dict[str, Any]](hass, 1, f"purecharged_day_baseline_{entry_id}")
        self.data: dict[str, Any] = {
            "date": None,
            "base": {},
            "last": {},
        }

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self.data["date"] = stored.get("date")
            self.data["base"] = dict(stored.get("base") or {})
            self.data["last"] = dict(stored.get("last") or {})

    async def async_update(self, today: str, values: dict[str, float | None]) -> None:
        changed = False
        if self.data["date"] != today:
            for key, value in values.items():
                last = self.data["last"].get(key)
                self.data["base"][key] = last if last is not None else value
            self.data["date"] = today
            changed = True
        for key, value in values.items():
            if value is not None and self.data["last"].get(key) != value:
                self.data["last"][key] = value
                changed = True
            if key not in self.data["base"] and value is not None:
                self.data["base"][key] = value
                changed = True
        if changed:
            await self._store.async_save(self.data)

    def today(self, key: str, current: float | None) -> float | None:
        base = self.data["base"].get(key)
        if current is None or base is None:
            return None
        delta = current - base
        if delta < 0:
            delta = current
        return round(delta, 2)
