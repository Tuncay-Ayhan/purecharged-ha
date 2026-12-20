from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import time
from typing import Any

import aiohttp
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DEFAULT_API_BASE


_LOGGER = logging.getLogger(__name__)

RATE_LIMIT_BLOCK_SECONDS = 1800
_RATE_LIMIT_HINTS = ("too many", "too_many", "te veel", "rate limit", "rate_limit")

# When PureCharged blocks logins it says for how long. The block is kept per
# account here, so a new setup or Reconfigure does not try again too early.
_BLOCKED_UNTIL: dict[str, float] = {}


def _block_key(email: str) -> str:
    return (email or "").strip().lower()


def _blocked_minutes(email: str) -> int:
    remaining = _BLOCKED_UNTIL.get(_block_key(email), 0.0) - time.monotonic()
    return max(0, math.ceil(remaining / 60))


def _parse_block_minutes(text: str) -> int:
    """Read "Try again in 24 minute(s)" from the reply; fall back to 30 minutes."""
    try:
        message = json.loads(text)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = text
    match = re.search(r"(\d+)\s*minute", str(message), re.IGNORECASE)
    return int(match.group(1)) + 1 if match else RATE_LIMIT_BLOCK_SECONDS // 60


class PureChargedApiError(Exception):
    """Raised when the PureCharged API cannot be used."""


class PureChargedRateLimited(PureChargedApiError):
    """PureCharged blocks logins for a while."""

    def __init__(self, minutes: int) -> None:
        super().__init__("rate_limited")
        self.minutes = minutes


class PureChargedApi:
    """Small async client for the PureCharged/E-Flux API."""

    def __init__(
        self,
        hass,
        base_url: str = DEFAULT_API_BASE,
        token: str = "",
        device_token: str | None = None,
        email: str = "",
        password: str = "",
    ) -> None:
        self.hass = hass
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.device_token = device_token
        self.email = email
        self.password = password
        self._session = async_get_clientsession(hass)
        self._login_lock = asyncio.Lock()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }

    async def _login(self, session: aiohttp.ClientSession | None = None) -> None:
        if not self.email or not self.password:
            raise PureChargedApiError("invalid_auth")
        waiting = _blocked_minutes(self.email)
        if waiting:
            raise PureChargedRateLimited(waiting)

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Provider": "6627a4f888f6d8001deba4c9",
            "x-source": "dashboard",
            "Origin": "https://my.purecharged.com",
            "Referer": "https://my.purecharged.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/152.0.0.0 Safari/537.36",
            "Accept-Language": "nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        try:
            request_session = session or self._session
            async with request_session.post(
                f"{self.base_url}/auth/login",
                headers=headers,
                json={"email": self.email, "password": self.password},
                timeout=aiohttp.ClientTimeout(total=20),
            ) as response:
                if response.status != 200:
                    text = (await response.text())[:500]
                    _LOGGER.warning(
                        "PureCharged login was not accepted: HTTP %s, reply: %s",
                        response.status,
                        text[:200],
                    )
                    if response.status == 429 or any(h in text.lower() for h in _RATE_LIMIT_HINTS):
                        minutes = _parse_block_minutes(text)
                        _BLOCKED_UNTIL[_block_key(self.email)] = time.monotonic() + minutes * 60
                        raise PureChargedRateLimited(minutes)
                    if response.status in (401, 403):
                        raise PureChargedApiError("invalid_auth")
                    raise PureChargedApiError(f"Login failed (HTTP {response.status}): {text}")
                result = await response.json()
        except PureChargedApiError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PureChargedApiError(f"cannot_connect: {err}") from err

        data = result.get("data") or {}
        token = data.get("token")
        if not token:
            raise PureChargedApiError("Login response did not contain a token")
        self.token = token
        self.device_token = data.get("deviceToken") or self.device_token

    async def _async_relogin(self, failed_token: str) -> None:
        """Sign in again, once, even when several requests fail at the same time.

        Every login renews the token and signs you out of the website, and
        PureCharged blocks accounts that log in too often. So only one login runs
        at a time, a token that was already renewed is not renewed again, and
        nothing is tried while PureCharged blocks the account.
        """
        async with self._login_lock:
            if self.token != failed_token:
                return
            await self._login()

    async def _get(self, path: str, retry_auth: bool = True) -> dict[str, Any]:
        used_token = self.token
        try:
            async with self._session.get(
                f"{self.base_url}/{path.lstrip('/')}",
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=20),
            ) as response:
                if response.status in (401, 403):
                    if retry_auth and self.email and self.password:
                        await self._async_relogin(used_token)
                        return await self._get(path, retry_auth=False)
                    raise PureChargedApiError("invalid_auth")
                if response.status == 429:
                    _BLOCKED_UNTIL[_block_key(self.email)] = time.monotonic() + RATE_LIMIT_BLOCK_SECONDS
                    raise PureChargedRateLimited(RATE_LIMIT_BLOCK_SECONDS // 60)
                if response.status != 200:
                    text = (await response.text())[:500]
                    raise PureChargedApiError(f"HTTP {response.status}: {text}")
                try:
                    return await response.json()
                except Exception as err:
                    raise PureChargedApiError(f"Invalid JSON response: {err}") from err
        except PureChargedApiError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PureChargedApiError(f"cannot_connect: {err}") from err

    async def async_login(self, email: str, password: str) -> dict[str, str]:
        """Authenticate using a short-lived HTTP session.

        PureCharged's login endpoint behaves differently from the authenticated
        API endpoints in some environments. Keeping the login request on a
        short-lived session preserves the known-working login behaviour, while
        normal API polling still uses Home Assistant's shared session.
        """
        old_email, old_password = self.email, self.password
        self.email, self.password = email, password
        try:
            timeout = aiohttp.ClientTimeout(total=20)
            async with aiohttp.ClientSession(timeout=timeout) as login_session:
                await self._login(session=login_session)
        except Exception:
            self.email, self.password = old_email, old_password
            raise
        return {"token": self.token, "device_token": self.device_token or ""}

    async def async_get_account(self) -> dict[str, Any]:
        return await self._get("accounts/self")

    async def async_get_user(self) -> dict[str, Any]:
        return await self._get("users/me")

    async def async_get_cards(self) -> dict[str, Any]:
        return await self._get("cards/mine")

    async def async_get_sessions(self) -> dict[str, Any]:
        """Fetch your own charging sessions, as shown on "My usage" in the dashboard.

        The response holds the sessions in ``data`` and the totals (sessions, kWh,
        duration and costs) in ``meta``.
        """
        api_root = self.base_url.rsplit("/1", 1)[0] if self.base_url.endswith("/1") else self.base_url.rstrip("/")
        url = f"{api_root}/1/sessions/mine"
        headers = {
            **self._headers(),
            "Content-Type": "application/json",
            "Provider": "6627a4f888f6d8001deba4c9",
            "x-source": "dashboard",
            "Origin": "https://my.purecharged.com",
            "Referer": "https://my.purecharged.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/152.0.0.0 Safari/537.36",
            "Accept-Language": "nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        payload = {
            "limit": 100,
            "skip": 0,
            "sort": {"order": "desc", "field": "startedAt"},
        }

        async def request_sessions() -> dict[str, Any]:
            async with self._session.post(
                url,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=25),
            ) as response:
                if response.status in (401, 403):
                    # The other requests of this update just worked with this token,
                    # so this is a permission problem, not an expired login. Do not
                    # sign in again: every login signs you out of the website.
                    raise PureChargedApiError("sessions_forbidden")
                if response.status != 200:
                    body = (await response.text())[:300]
                    raise PureChargedApiError(f"Sessions API HTTP {response.status}: {body}")
                try:
                    result = await response.json()
                except Exception as err:
                    raise PureChargedApiError(f"Invalid sessions JSON response: {err}") from err
                if not isinstance(result, dict) or not isinstance(result.get("data"), list):
                    raise PureChargedApiError("Unexpected sessions API response format")
                return result

        try:
            return await request_sessions()
        except PureChargedApiError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PureChargedApiError(f"cannot_connect: {err}") from err

    async def async_test_connection(self) -> None:
        await self._get("accounts/self")
