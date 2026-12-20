from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PureChargedApi, PureChargedApiError, PureChargedRateLimited
from .const import CONF_DEVICE_TOKEN, CONF_TOKEN, DEFAULT_SCAN_INTERVAL
from homeassistant.util import dt as dt_util

from .storage import PureChargedDayBaseline, PureChargedSessionStore

_LOGGER = logging.getLogger(__name__)


class PureChargedCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinates current PureCharged data without retaining history in HA state."""

    def __init__(self, hass, api: PureChargedApi, entry: ConfigEntry) -> None:
        self.api = api
        self.entry = entry
        self.session_store = PureChargedSessionStore(hass, entry.entry_id)
        self.day_baseline = PureChargedDayBaseline(hass, entry.entry_id)
        self.last_update_success_time: datetime | None = None
        self.last_session_update_error: str | None = None
        super().__init__(
            hass,
            logger=_LOGGER,
            name="PureCharged",
            config_entry=entry,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
            update_method=self._async_update_data,
        )

    async def async_load_history(self) -> None:
        await self.session_store.async_load()
        await self.day_baseline.async_load()

    @staticmethod
    def _usage_values(data: dict[str, Any]) -> dict[str, float | None]:
        def number(value: Any) -> float | None:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        user = data.get("user") or {}
        return {
            "user": number(user.get("usage")),
            "account": number((user.get("account") or {}).get("usage")),
        }

    def _persist_tokens(self) -> None:
        """Store a refreshed token so a restart does not need a new login."""
        if self.api.token and self.api.token != self.entry.data.get(CONF_TOKEN):
            self.hass.config_entries.async_update_entry(
                self.entry,
                data={
                    **self.entry.data,
                    CONF_TOKEN: self.api.token,
                    CONF_DEVICE_TOKEN: self.api.device_token or "",
                },
            )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            account, user, cards = await asyncio.gather(
                self.api.async_get_account(),
                self.api.async_get_user(),
                self.api.async_get_cards(),
            )

            data: dict[str, Any] = {
                "account": account.get("data", {}),
                "user": user.get("data", {}),
                "cards": cards.get("data", []),
                "sessions": [],
                "session_meta": {},
            }

            try:
                sessions = await self.api.async_get_sessions()
                current_sessions = sessions.get("data", [])
                data["sessions"] = current_sessions
                data["session_meta"] = sessions.get("meta", {})
                await self.session_store.async_merge(current_sessions)
                self.last_session_update_error = None
            except PureChargedApiError as err:
                self.last_session_update_error = str(err)
                _LOGGER.warning("Unable to update charging sessions: %s", err)

            await self.day_baseline.async_update(
                dt_util.now().date().isoformat(), self._usage_values(data)
            )
            self._persist_tokens()
            self.last_update_success_time = datetime.now(timezone.utc)
            return data
        except PureChargedApiError as err:
            if str(err) == "invalid_auth":
                raise ConfigEntryAuthFailed(
                    "PureCharged rejected the stored login. Reconfigure the integration."
                ) from err
            if isinstance(err, PureChargedRateLimited):
                raise UpdateFailed(
                    "PureCharged blocks logins for this account for about "
                    f"{err.minutes} more minute(s). The integration waits and tries again later."
                ) from err
            raise UpdateFailed(str(err)) from err
