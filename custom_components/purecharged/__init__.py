"""The PureCharged (E-Flux) integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import PureChargedApi
from .const import CONF_DEVICE_TOKEN, CONF_EMAIL, CONF_PASSWORD, CONF_TOKEN, DEFAULT_API_BASE, DOMAIN
from .coordinator import PureChargedCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    api = PureChargedApi(
        hass=hass,
        base_url=DEFAULT_API_BASE,
        token=entry.data.get(CONF_TOKEN, ""),
        device_token=entry.data.get(CONF_DEVICE_TOKEN),
        email=entry.data.get(CONF_EMAIL, ""),
        password=entry.data.get(CONF_PASSWORD, ""),
    )

    coordinator = PureChargedCoordinator(hass, api, entry)
    await coordinator.async_load_history()
    # Raises ConfigEntryAuthFailed (starts reauthentication) when the login is
    # rejected and ConfigEntryNotReady (automatic retry) on network problems.
    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = {"api": api, "coordinator": coordinator}
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Bring entries from older versions up to the current config flow version."""
    if entry.version < 4:
        email = str(entry.data.get(CONF_EMAIL, "")).strip().lower()
        hass.config_entries.async_update_entry(
            entry,
            unique_id=entry.unique_id or (email or None),
            version=4,
        )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
