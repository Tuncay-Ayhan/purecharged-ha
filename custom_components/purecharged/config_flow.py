from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import PureChargedApi, PureChargedApiError, PureChargedRateLimited
from .const import CONF_DEVICE_TOKEN, CONF_TOKEN, DEFAULT_API_BASE, DOMAIN

_LOGGER = logging.getLogger(__name__)

_EMAIL_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="username"))
_PASSWORD_SELECTOR = TextSelector(
    TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="current-password")
)


class PureChargedConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 4
    _wait_minutes: int = 30

    async def _async_authenticate(
        self, email: str, password: str
    ) -> tuple[dict[str, str] | None, str | None]:
        """Log in and verify the account. Returns (auth, error_key)."""
        if not email or not password:
            return None, "invalid_auth"

        api = PureChargedApi(hass=self.hass, base_url=DEFAULT_API_BASE)
        try:
            auth = await api.async_login(email, password)
            await api.async_test_connection()
        except PureChargedApiError as err:
            _LOGGER.error("PureCharged login failed: %s", err)
            if str(err) == "invalid_auth":
                return None, "invalid_auth"
            if isinstance(err, PureChargedRateLimited):
                self._wait_minutes = err.minutes
                return None, "too_many_attempts"
            return None, "cannot_connect"
        except Exception:
            _LOGGER.exception("Unexpected PureCharged login error")
            return None, "unknown"
        return auth, None

    @staticmethod
    def _entry_data(email: str, password: str, auth: dict[str, str]) -> dict[str, Any]:
        return {
            CONF_EMAIL: email,
            CONF_PASSWORD: password,
            CONF_TOKEN: auth["token"],
            CONF_DEVICE_TOKEN: auth.get("device_token", ""),
        }

    # ------------------------------------------------------------------ setup
    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        email = ""
        if user_input is not None:
            email = user_input.get(CONF_EMAIL, "").strip()
            auth, error = await self._async_authenticate(email, user_input.get(CONF_PASSWORD, ""))
            if auth:
                await self.async_set_unique_id(email.lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="PureCharged",
                    data=self._entry_data(email, user_input[CONF_PASSWORD], auth),
                )
            errors["base"] = error or "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_EMAIL, default=email): _EMAIL_SELECTOR,
                vol.Required(CONF_PASSWORD): _PASSWORD_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={"minutes": str(self._wait_minutes)},
        )

    # ----------------------------------------------------------------- reauth
    async def async_step_reauth(self, entry_data: dict[str, Any]):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        email = entry.data.get(CONF_EMAIL, "")
        if user_input is not None:
            auth, error = await self._async_authenticate(email, user_input.get(CONF_PASSWORD, ""))
            if auth:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates=self._entry_data(email, user_input[CONF_PASSWORD], auth),
                )
            errors["base"] = error or "unknown"

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): _PASSWORD_SELECTOR}),
            description_placeholders={"email": email, "minutes": str(self._wait_minutes)},
            errors=errors,
        )

    # ------------------------------------------------------------ reconfigure
    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        email = entry.data.get(CONF_EMAIL, "")
        if user_input is not None:
            email = user_input.get(CONF_EMAIL, "").strip()
            auth, error = await self._async_authenticate(email, user_input.get(CONF_PASSWORD, ""))
            if auth and entry.unique_id and entry.unique_id != email.lower():
                auth, error = None, "wrong_account"
            if auth:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates=self._entry_data(email, user_input[CONF_PASSWORD], auth),
                )
            errors["base"] = error or "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_EMAIL, default=email): _EMAIL_SELECTOR,
                vol.Required(CONF_PASSWORD): _PASSWORD_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
            description_placeholders={"minutes": str(self._wait_minutes)},
        )
