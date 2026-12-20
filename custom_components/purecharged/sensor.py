from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN
from .coordinator import PureChargedCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: PureChargedCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    async_add_entities([
        PureChargedAccountSensor(coordinator),
        PureChargedUserSensor(coordinator),
        PureChargedActiveUsersSensor(coordinator),
        PureChargedActiveConnectorsSensor(coordinator),
        PureChargedEvseControllersSensor(coordinator),
        PureChargedCardSensor(coordinator),
        PureChargedSessionCountSensor(coordinator),
        PureChargedSessionEnergySensor(coordinator),
        PureChargedSessionDurationSensor(coordinator),
        PureChargedSessionCostSensor(coordinator),
        PureChargedActiveSessionsSensor(coordinator),
        PureChargedLastSessionSensor(coordinator),
        PureChargedSessionHistoryCountSensor(coordinator),
        PureChargedUserUsageSensor(coordinator),
        PureChargedAccountUsageSensor(coordinator),
        PureChargedStatusSensor(coordinator),
        PureChargedLastUpdateSensor(coordinator),
        # Additive entities: existing unique IDs above remain unchanged.
        PureChargedSessionCostInclVatSensor(coordinator),
        PureChargedSessionsThisMonthSensor(coordinator),
        PureChargedEnergyThisMonthSensor(coordinator),
        PureChargedCostsThisMonthSensor(coordinator),
        PureChargedSessionsThisYearSensor(coordinator),
        PureChargedEnergyThisYearSensor(coordinator),
        PureChargedCostsThisYearSensor(coordinator),
        PureChargedLastSessionLocationSensor(coordinator),
        PureChargedLastSessionOperatorSensor(coordinator),
        PureChargedLastSessionEnergySensor(coordinator),
        PureChargedLastSessionCostInclVatSensor(coordinator),
        PureChargedLastSessionDurationSensor(coordinator),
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

    @property
    def extra_state_attributes(self):
        account = self.coordinator.data.get("account", {})
        return {"account_name": account.get("name")}


class PureChargedAccountSensor(PureChargedBaseSensor):
    _attr_name = "Account"
    _attr_unique_id = "purecharged_account"
    _attr_icon = "mdi:office-building"

    @property
    def native_value(self):
        return self.coordinator.data["account"].get("name")


class PureChargedUserSensor(PureChargedBaseSensor):
    _attr_name = "User"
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
            "account_name": account.get("name"),
            "account_type": user.get("accountType"),
            "billing_country": user.get("accountBillingCountry"),
            "billing_currency": account.get("billingCurrency"),
            "num_cards": user.get("numCards"),
            "num_active_connectors": user.get("numActiveConnectors"),
            "num_evse_controllers": user.get("numEvseControllers"),
            "card_statuses": user.get("cardStatuses") or [],
            "platform_features": [
                item.get("name") for item in user.get("platformFeatures", [])
                if isinstance(item, dict) and item.get("name")
            ],
        }


class PureChargedActiveUsersSensor(PureChargedBaseSensor):
    _attr_name = "Active users"
    _attr_unique_id = "purecharged_active_users"
    _attr_icon = "mdi:account-multiple"

    @property
    def native_value(self):
        return self.coordinator.data["account"].get("activeUsers")


class PureChargedActiveConnectorsSensor(PureChargedBaseSensor):
    _attr_name = "Active connectors"
    _attr_unique_id = "purecharged_active_connectors"
    _attr_icon = "mdi:ev-plug-type2"

    @property
    def native_value(self):
        return self.coordinator.data["user"].get("numActiveConnectors")


class PureChargedEvseControllersSensor(PureChargedBaseSensor):
    _attr_name = "EVSE controllers"
    _attr_unique_id = "purecharged_evse_controllers"
    _attr_icon = "mdi:ev-station"

    @property
    def native_value(self):
        return self.coordinator.data["user"].get("numEvseControllers")


class PureChargedCardSensor(PureChargedBaseSensor):
    _attr_name = "Charging card"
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
    _attr_name = "Charging sessions"
    _attr_unique_id = "purecharged_session_count"
    _attr_icon = "mdi:counter"

    @property
    def native_value(self):
        return (self.coordinator.data.get("session_meta") or {}).get("total", len(self.sessions))


class PureChargedSessionEnergySensor(PureChargedSessionBaseSensor):
    _attr_name = "Charging energy"
    _attr_unique_id = "purecharged_session_energy"
    _attr_icon = "mdi:lightning-bolt"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = "kWh"
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return self.stats.get("totalKwh")


class PureChargedSessionDurationSensor(PureChargedSessionBaseSensor):
    _attr_name = "Charging duration"
    _attr_unique_id = "purecharged_session_duration"
    _attr_icon = "mdi:timer-outline"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "s"
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return self.stats.get("totalDurationSeconds")


class PureChargedSessionCostSensor(PureChargedSessionBaseSensor):
    _attr_name = "Charging costs"
    _attr_unique_id = "purecharged_session_cost"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return self.stats.get("totalCosts")


class PureChargedActiveSessionsSensor(PureChargedSessionBaseSensor):
    _attr_name = "Active charging sessions"
    _attr_unique_id = "purecharged_active_sessions"
    _attr_icon = "mdi:ev-station"

    @property
    def native_value(self):
        return sum(1 for session in self.sessions if not session.get("endedAt"))

    @property
    def extra_state_attributes(self):
        active = [self.session_attributes(session) for session in self.sessions if not session.get("endedAt")]
        return {"sessions": active}


class PureChargedLastSessionSensor(PureChargedSessionBaseSensor):
    _attr_name = "Last charging session"
    _attr_unique_id = "purecharged_last_session"
    _attr_icon = "mdi:history"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def _latest_session(self) -> dict | None:
        if self.sessions:
            return max(
                self.sessions,
                key=lambda item: item.get("startedAt") or item.get("createdAt") or "",
            )
        return self.coordinator.session_store.latest()

    @property
    def native_value(self):
        session = self._latest_session
        return (session or {}).get("endedAt") or (session or {}).get("startedAt")

    @property
    def extra_state_attributes(self):
        session = self._latest_session
        return self.session_attributes(session) if session else {}


class PureChargedSessionHistoryCountSensor(PureChargedBaseSensor):
    _attr_name = "Stored session history"
    _attr_unique_id = "purecharged_session_history_count"
    _attr_icon = "mdi:database-clock"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.coordinator.session_store.count()


class PureChargedUserUsageSensor(PureChargedBaseSensor):
    _attr_name = "User billed usage"
    _attr_unique_id = "purecharged_user_usage"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.coordinator.data["user"].get("usage")


class PureChargedAccountUsageSensor(PureChargedBaseSensor):
    _attr_name = "Account billed usage"
    _attr_unique_id = "purecharged_account_usage"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return (self.coordinator.data["user"].get("account") or {}).get("usage")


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
            elif period == "year" and local_stamp.year == now.year:
                output.append(session)
        return output


class PureChargedSessionCostInclVatSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging costs incl. VAT"
    _attr_unique_id = "purecharged_session_cost_incl_vat"
    _attr_icon = "mdi:cash-check"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return round(sum(self._vat_cost(item) for item in self.sessions), 2)


class PureChargedSessionsThisMonthSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging sessions this month"
    _attr_unique_id = "purecharged_sessions_this_month"
    _attr_icon = "mdi:calendar-month"

    @property
    def native_value(self):
        return len(self._period_sessions("month"))


class PureChargedEnergyThisMonthSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging energy this month"
    _attr_unique_id = "purecharged_energy_this_month"
    _attr_icon = "mdi:lightning-bolt"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = "kWh"
    _attr_suggested_display_precision = 3
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return round(sum(self._energy(item) for item in self._period_sessions("month")), 3)


class PureChargedCostsThisMonthSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging costs this month"
    _attr_unique_id = "purecharged_costs_this_month"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return round(sum(self._ex_vat_cost(item) for item in self._period_sessions("month")), 2)


class PureChargedSessionsThisYearSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging sessions this year"
    _attr_unique_id = "purecharged_sessions_this_year"
    _attr_icon = "mdi:calendar"

    @property
    def native_value(self):
        return len(self._period_sessions("year"))


class PureChargedEnergyThisYearSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging energy this year"
    _attr_unique_id = "purecharged_energy_this_year"
    _attr_icon = "mdi:lightning-bolt"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = "kWh"
    _attr_suggested_display_precision = 3
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return round(sum(self._energy(item) for item in self._period_sessions("year")), 3)


class PureChargedCostsThisYearSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Charging costs this year"
    _attr_unique_id = "purecharged_costs_this_year"
    _attr_icon = "mdi:currency-eur"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return round(sum(self._ex_vat_cost(item) for item in self._period_sessions("year")), 2)


class PureChargedLastSessionLocationSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Last session location"
    _attr_unique_id = "purecharged_last_session_location"
    _attr_icon = "mdi:map-marker"

    @property
    def native_value(self):
        session = self.latest_session or {}
        location = session.get("location") or {}
        parts = [location.get("address"), location.get("postalCode"), location.get("city")]
        return ", ".join(str(part).strip() for part in parts if part)


class PureChargedLastSessionOperatorSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Last session operator"
    _attr_unique_id = "purecharged_last_session_operator"
    _attr_icon = "mdi:ev-station"

    @property
    def native_value(self):
        session = self.latest_session or {}
        return (session.get("externalProvider") or {}).get("name")


class PureChargedLastSessionEnergySensor(PureChargedExtendedSessionSensor):
    _attr_name = "Last session energy"
    _attr_unique_id = "purecharged_last_session_energy"
    _attr_icon = "mdi:lightning-bolt"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = "kWh"
    _attr_suggested_display_precision = 3
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        session = self.latest_session or {}
        value = session.get("kwh")
        return round(float(value), 3) if value is not None else None


class PureChargedLastSessionCostInclVatSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Last session cost incl. VAT"
    _attr_unique_id = "purecharged_last_session_cost_incl_vat"
    _attr_icon = "mdi:cash-check"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        session = self.latest_session
        return round(self._vat_cost(session), 2) if session else None


class PureChargedLastSessionDurationSensor(PureChargedExtendedSessionSensor):
    _attr_name = "Last session duration"
    _attr_unique_id = "purecharged_last_session_duration"
    _attr_icon = "mdi:timer-outline"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "s"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        session = self.latest_session or {}
        value = session.get("durationSeconds")
        return round(float(value)) if value is not None else None
