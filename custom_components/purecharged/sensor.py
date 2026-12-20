from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN
from .coordinator import PureChargedCoordinator


# Account-wide entities that were removed in 1.1.0. Only data that belongs to
# the signed-in user is exposed now.
REMOVED_UNIQUE_IDS = (
    "purecharged_account",
    "purecharged_account_usage",
    "purecharged_active_users",
    "purecharged_active_connectors",
    "purecharged_evse_controllers",
    "purecharged_last_session",
    "purecharged_session_cost_incl_vat",
    "purecharged_energy_this_month",
    "purecharged_costs_this_month",
    "purecharged_sessions_this_year",
    "purecharged_energy_this_year",
    "purecharged_costs_this_year",
    "purecharged_last_session_operator",
    "purecharged_last_session_energy",
    "purecharged_last_session_cost_incl_vat",
    "purecharged_last_session_duration",
    "purecharged_energy_today",
    "purecharged_costs_today",
    "purecharged_active_sessions",
    "purecharged_sessions_this_month",
    "purecharged_last_session_location",
    "purecharged_sessions_today",
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: PureChargedCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    registry = er.async_get(hass)
    for unique_id in REMOVED_UNIQUE_IDS:
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, unique_id)
        if entity_id:
            registry.async_remove(entity_id)

    async_add_entities([
        PureChargedUserSensor(coordinator),
        PureChargedCardSensor(coordinator),
        PureChargedSessionCountSensor(coordinator),
        PureChargedSessionEnergySensor(coordinator),
        PureChargedSessionDurationSensor(coordinator),
        PureChargedSessionCostSensor(coordinator),
        PureChargedSessionHistoryCountSensor(coordinator),
        PureChargedUserUsageSensor(coordinator),
        PureChargedStatusSensor(coordinator),
        PureChargedLastUpdateSensor(coordinator),
        # Additive entities: existing unique IDs above remain unchanged.
        PureChargedUserUsageTodaySensor(coordinator),
        PureChargedOtherUsersUsageTodaySensor(coordinator),
        PureChargedUsageShareSensor(coordinator),
        PureChargedFairShareSensor(coordinator),
        PureChargedShareDifferenceSensor(coordinator),
        PureChargedShareVsFairSensor(coordinator),
        PureChargedOtherUsersUsageSensor(coordinator),
    ])


class PureChargedBaseSensor(CoordinatorEntity[PureChargedCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: PureChargedCoordinator) -> None:
        super().__init__(coordinator)
        account = coordinator.data.get("account", {})
        self._attr_device_info = {
            "identifiers": {(DOMAIN, account.get("id", "purecharged"))},
            "name": "PureCharged",
            "manufacturer": "PureCharged (E-Flux platform)",
            "model": "PureCharged Account",
            "configuration_url": "https://my.purecharged.com/",
        }

class PureChargedUserSensor(PureChargedBaseSensor):
    _attr_name = "User name"
    _attr_unique_id = "purecharged_user"
    _attr_icon = "mdi:account"

    @property
    def native_value(self):
        return self.coordinator.data["user"].get("name")

    @property
    def extra_state_attributes(self):
        user = self.coordinator.data["user"]
        account = user.get("account") or {}
        return {
            "email": user.get("email"),
            "roles": user.get("roles") or [],
            "is_active": user.get("isActive"),
            "language": user.get("defaultLangCode"),
            "account_type": user.get("accountType"),
            "billing_country": user.get("accountBillingCountry"),
            "billing_currency": account.get("billingCurrency"),
            "num_cards": user.get("numCards"),
            "card_statuses": user.get("cardStatuses") or [],
            "platform_features": [
                item.get("name") for item in user.get("platformFeatures", [])
                if isinstance(item, dict) and item.get("name")
            ],
        }


class PureChargedCardSensor(PureChargedBaseSensor):
    _attr_name = "Card status"
    _attr_unique_id = "purecharged_card_status"
    _attr_icon = "mdi:card-account-details"

    @property
    def native_value(self):
        cards = self.coordinator.data.get("cards", [])
        return cards[0].get("status", "unknown") if cards else "No card"


class PureChargedSessionBaseSensor(PureChargedBaseSensor):
    @property
    def sessions(self) -> list[dict]:
        return self.coordinator.data.get("sessions", [])

    @property
    def stats(self) -> dict:
        return (self.coordinator.data.get("session_meta") or {}).get("stats") or {}

    @staticmethod
    def session_attributes(session: dict) -> dict:
        location = session.get("location") or {}
        price = session.get("priceWithFX") or {}
        provider = session.get("externalProvider") or {}
        return {
            "id": session.get("id"),
            "user": (session.get("user") or {}).get("name"),
            "cardholder": session.get("nameOnCard"),
            "started_at": session.get("startedAt"),
            "ended_at": session.get("endedAt"),
            "duration_seconds": session.get("durationSeconds"),
            "kwh": session.get("kwh"),
            "cost_excl_vat": session.get("externalCalculatedPrice"),
            "cost_incl_vat": price.get("targetAmountWithVAT"),
            "vat_percentage": (session.get("vatInfo") or {}).get("vatPercentage"),
            "operator": provider.get("name"),
            "address": location.get("address"),
            "postal_code": location.get("postalCode"),
            "city": location.get("city"),
            "country": location.get("countryCode"),
        }


class PureChargedSessionCountSensor(PureChargedSessionBaseSensor):
    _attr_name = "Total sessions"
    _attr_unique_id = "purecharged_session_count"
    _attr_icon = "mdi:counter"

    @property
    def native_value(self):
        return (self.coordinator.data.get("session_meta") or {}).get("total", len(self.sessions))

class PureChargedSessionEnergySensor(PureChargedSessionBaseSensor):
    _attr_name = "Total energy"
    _attr_unique_id = "purecharged_session_energy"
    _attr_icon = "mdi:lightning-bolt"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = "kWh"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    @property
    def native_value(self):
        return self.stats.get("totalKwh")

class PureChargedSessionDurationSensor(PureChargedSessionBaseSensor):
    _attr_name = "Total time"
    _attr_unique_id = "purecharged_session_duration"
    _attr_icon = "mdi:timer-outline"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "h"
    _attr_suggested_display_precision = 1
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        seconds = self.stats.get("totalDurationSeconds")
        if seconds is None:
            return None
        return round(float(seconds) / 3600, 4)

    @property
    def extra_state_attributes(self):
        seconds = self.stats.get("totalDurationSeconds")
        if seconds is None:
            return {}
        seconds = int(seconds)
        days, rest = divmod(seconds, 86400)
        hours, rest = divmod(rest, 3600)
        minutes = rest // 60
        text = (f"{days} d " if days else "") + f"{hours} h {minutes} min"
        return {"formatted": text, "seconds": seconds}

class PureChargedSessionCostSensor(PureChargedSessionBaseSensor):
    _attr_name = "Total costs"
    _attr_unique_id = "purecharged_session_cost"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return self.stats.get("totalCosts")


class PureChargedSessionHistoryCountSensor(PureChargedBaseSensor):
    _attr_name = "Stored sessions"
    _attr_unique_id = "purecharged_session_history_count"
    _attr_icon = "mdi:database-clock"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.coordinator.session_store.count()


class PureChargedUserUsageSensor(PureChargedBaseSensor):
    _attr_name = "Billed this month"
    _attr_unique_id = "purecharged_user_usage"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.coordinator.data["user"].get("usage")


class PureChargedStatusSensor(PureChargedBaseSensor):
    _attr_name = "API status"
    _attr_unique_id = "purecharged_api_status"
    _attr_icon = "mdi:cloud-check-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return "Connected"


class PureChargedLastUpdateSensor(PureChargedBaseSensor):
    _attr_name = "Last API update"
    _attr_unique_id = "purecharged_last_api_update"
    _attr_icon = "mdi:clock-check-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        return self.coordinator.last_update_success_time


# The following entities are additive. Do not rename or change the unique IDs
# of the existing entities above: Home Assistant uses them to preserve entity IDs.
class PureChargedExtendedSessionSensor(PureChargedSessionBaseSensor):
    """Base helpers for additional session sensors."""

    @property
    def history(self) -> list[dict]:
        return list(self.coordinator.session_store.sessions.values())

    @property
    def latest_session(self) -> dict | None:
        candidates = self.sessions or self.history
        if not candidates:
            return None
        return max(
            candidates,
            key=lambda item: item.get("startedAt") or item.get("createdAt") or "",
        )

    @staticmethod
    def _vat_cost(session: dict) -> float:
        price = session.get("priceWithFX") or {}
        value = price.get("targetAmountWithVAT")
        if value is None:
            value = price.get("originalAmountWithVAT")
        return float(value or 0)

    @staticmethod
    def _ex_vat_cost(session: dict) -> float:
        return float(session.get("externalCalculatedPrice") or 0)

    @staticmethod
    def _energy(session: dict) -> float:
        return float(session.get("kwh") or 0)

    @staticmethod
    def _date(session: dict):
        from datetime import datetime
        raw = session.get("endedAt") or session.get("startedAt") or session.get("createdAt")
        if not raw:
            return None
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None

    def _period_sessions(self, period: str) -> list[dict]:
        from datetime import datetime
        now = datetime.now().astimezone()
        output = []
        for session in self.history:
            stamp = self._date(session)
            if stamp is None:
                continue
            local_stamp = stamp.astimezone()
            if period == "month" and (local_stamp.year, local_stamp.month) == (now.year, now.month):
                output.append(session)
            elif period == "day" and local_stamp.date() == now.date():
                output.append(session)
            elif period == "year" and local_stamp.year == now.year:
                output.append(session)
        return output


class PureChargedShareBaseSensor(PureChargedBaseSensor):
    """Your share of the billed usage, calculated from the data PureCharged returns.

    The account totals are only used for these calculations and are not
    exposed as entities.
    """

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    @property
    def _user_usage(self) -> float | None:
        return self._number(self.coordinator.data["user"].get("usage"))

    @property
    def _account_usage(self) -> float | None:
        return self._number((self.coordinator.data["user"].get("account") or {}).get("usage"))

    @property
    def _active_users(self) -> float | None:
        return self._number(self.coordinator.data["account"].get("activeUsers"))

    @property
    def _share(self) -> float | None:
        if self._user_usage is None or not self._account_usage:
            return None
        return self._user_usage / self._account_usage * 100

    @property
    def _fair_share(self) -> float | None:
        if not self._active_users:
            return None
        return 100 / self._active_users

    @staticmethod
    def _number(value) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


class PureChargedUsageShareSensor(PureChargedShareBaseSensor):
    _attr_name = "Share mine"
    _attr_unique_id = "purecharged_usage_share"
    _attr_icon = "mdi:chart-pie"
    _attr_native_unit_of_measurement = "%"

    @property
    def native_value(self):
        share = self._share
        return None if share is None else round(share, 2)


class PureChargedFairShareSensor(PureChargedShareBaseSensor):
    _attr_name = "Share fair"
    _attr_unique_id = "purecharged_fair_share"
    _attr_icon = "mdi:scale-balance"
    _attr_native_unit_of_measurement = "%"

    @property
    def native_value(self):
        fair = self._fair_share
        return None if fair is None else round(fair, 2)


class PureChargedShareDifferenceSensor(PureChargedShareBaseSensor):
    """Your share minus the fair share, in percentage points."""

    _attr_name = "Share difference"
    _attr_unique_id = "purecharged_share_difference"
    _attr_icon = "mdi:plus-minus-variant"
    _attr_native_unit_of_measurement = "%"

    @property
    def native_value(self):
        share, fair = self._share, self._fair_share
        if share is None or fair is None:
            return None
        return round(share - fair, 2)


class PureChargedShareVsFairSensor(PureChargedShareBaseSensor):
    """Your share compared to the fair share, as a relative percentage."""

    _attr_name = "Share vs fair"
    _attr_unique_id = "purecharged_share_vs_fair"
    _attr_icon = "mdi:percent-outline"
    _attr_native_unit_of_measurement = "%"

    @property
    def native_value(self):
        share, fair = self._share, self._fair_share
        if share is None or not fair:
            return None
        return round((share / fair - 1) * 100, 1)


class PureChargedOtherUsersUsageSensor(PureChargedShareBaseSensor):
    _attr_name = "Billed others this month"
    _attr_unique_id = "purecharged_other_users_usage"
    _attr_icon = "mdi:account-group-outline"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"

    @property
    def native_value(self):
        if self._user_usage is None or self._account_usage is None:
            return None
        return round(self._account_usage - self._user_usage, 2)


class PureChargedUserUsageTodaySensor(PureChargedBaseSensor):
    """Billed usage added today. Counts from the moment the integration was installed."""

    _attr_name = "Billed today"
    _attr_unique_id = "purecharged_user_usage_today"
    _attr_icon = "mdi:calendar-today"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2

    @property
    def native_value(self):
        try:
            current = float(self.coordinator.data["user"].get("usage"))
        except (TypeError, ValueError):
            return None
        return self.coordinator.day_baseline.today("user", current)


class PureChargedOtherUsersUsageTodaySensor(PureChargedBaseSensor):
    """Billed usage of the other users added today. Counts from the moment of installation."""

    _attr_name = "Billed others today"
    _attr_unique_id = "purecharged_other_users_usage_today"
    _attr_icon = "mdi:account-group-outline"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2

    @property
    def native_value(self):
        user = self.coordinator.data.get("user") or {}
        try:
            mine = float(user.get("usage"))
            account = float((user.get("account") or {}).get("usage"))
        except (TypeError, ValueError):
            return None
        baseline = self.coordinator.day_baseline
        mine_today = baseline.today("user", mine)
        account_today = baseline.today("account", account)
        if mine_today is None or account_today is None:
            return None
        return round(max(account_today - mine_today, 0), 2)
