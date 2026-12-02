"""Read-only MAUO KPI sensors backed by existing HA entities."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import UnitOfPower, UnitOfTemperature
from homeassistant.helpers.event import async_track_event, async_track_state_change_event

from .const import CONF_HEAT_PUMP, CONF_POWER, CONF_ROOM_TEMPERATURE, DOMAIN
from .engine_client import summarize_baseline


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MauoComfortGap(hass, entry, data), MauoPower(hass, entry, data), MauoBaselineSamples(hass, entry, data), MauoLastShadowGap(hass, entry, data), MauoAveragePower(hass, entry, data), MauoAverageGap(hass, entry, data), MauoBaselineCost(hass, entry, data), MauoProjectedSavings(hass, entry, data), MauoSimulationSavings(hass, entry, data), MauoSimulationComfortHours(hass, entry, data), MauoSimulationReport(hass, entry, data), MauoDataSharingStatus(hass, entry, data)], True)


class _MauoSensor(SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, hass, entry, data):
        self.hass, self.entry, self.data = hass, entry, data
        self._attr_unique_id = f"{entry.entry_id}_{self.__class__.__name__.lower()}"

    async def async_added_to_hass(self):
        self.async_on_remove(async_track_state_change_event(self.hass, list(self._source_entities()), self._state_changed))
        self.async_on_remove(async_track_event(self.hass, f"{DOMAIN}_shadow_result", self._shadow_changed))
        self.async_on_remove(async_track_event(self.hass, f"{DOMAIN}_simulation_result", self._shadow_changed))
        self.async_on_remove(async_track_event(self.hass, f"{DOMAIN}_data_consent_changed", self._shadow_changed))

    def _source_entities(self):
        return {self.data.get(CONF_ROOM_TEMPERATURE, ""), self.data.get(CONF_POWER, "")}

    async def _state_changed(self, event):
        self.async_write_ha_state()

    async def _shadow_changed(self, event):
        self.async_write_ha_state()


class MauoComfortGap(_MauoSensor):
    _attr_name = "Comfort gap"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    @property
    def native_value(self):
        state = self.hass.states.get(self.data.get(CONF_ROOM_TEMPERATURE))
        try:
            return round(max(0.0, float(self.data.get("comfort_setpoint", 20.5)) - float(state.state)), 2)
        except (AttributeError, TypeError, ValueError):
            return None


class MauoPower(_MauoSensor):
    _attr_name = "Observed heat pump power"
    _attr_native_unit_of_measurement = UnitOfPower.KILO_WATT

    @property
    def native_value(self):
        state = self.hass.states.get(self.data.get(CONF_POWER))
        try:
            return round(float(state.state), 2)
        except (AttributeError, TypeError, ValueError):
            return None


class MauoBaselineSamples(_MauoSensor):
    _attr_name = "Baseline samples"
    _attr_native_unit_of_measurement = "samples"

    @property
    def native_value(self):
        return len(self.data.get("history", []))


class MauoLastShadowGap(_MauoSensor):
    _attr_name = "Last shadow comfort gap"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    @property
    def native_value(self):
        snapshot = self.data.get("last_shadow_snapshot")
        if not snapshot and self.data.get("history"):
            snapshot = self.data["history"][-1]
        return snapshot.get("comfort_gap_c") if snapshot else None


class _BaselineSummarySensor(_MauoSensor):
    @property
    def summary(self):
        return summarize_baseline(self.data.get("history", []))


class MauoAveragePower(_BaselineSummarySensor):
    _attr_name = "Baseline average power"
    _attr_native_unit_of_measurement = UnitOfPower.KILO_WATT

    @property
    def native_value(self):
        return self.summary["average_power_kw"]


class MauoAverageGap(_BaselineSummarySensor):
    _attr_name = "Baseline average comfort gap"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    @property
    def native_value(self):
        return self.summary["average_comfort_gap_c"]


class MauoBaselineCost(_BaselineSummarySensor):
    _attr_name = "Baseline estimated cost"
    _attr_native_unit_of_measurement = "EUR"

    @property
    def native_value(self):
        return self.summary["estimated_cost_eur"]


class MauoProjectedSavings(_BaselineSummarySensor):
    _attr_name = "Projected shadow savings"
    _attr_native_unit_of_measurement = "EUR"

    @property
    def native_value(self):
        return self.summary["estimated_savings_eur"]


class MauoSimulationSavings(_MauoSensor):
    _attr_name = "Seven day simulated savings"
    _attr_native_unit_of_measurement = "EUR"

    @property
    def native_value(self):
        return (self.data.get("simulation_result") or {}).get("summary", {}).get("estimated_savings_eur")


class MauoSimulationComfortHours(_MauoSensor):
    _attr_name = "Seven day simulated comfort violations"
    _attr_native_unit_of_measurement = "h"

    @property
    def native_value(self):
        return (self.data.get("simulation_result") or {}).get("summary", {}).get("comfort_violations_hours")


class MauoSimulationReport(_MauoSensor):
    _attr_name = "Seven day simulation report"

    @property
    def native_value(self):
        result = self.data.get("simulation_result")
        if not result:
            return "not_run"
        summary = result.get("summary", {})
        return "review_ready" if summary.get("hours") == 168 else "incomplete"

    @property
    def extra_state_attributes(self):
        result = self.data.get("simulation_result") or {}
        summary = result.get("summary", {})
        return {
            "source": result.get("source", "not_available"),
            "scenario": result.get("scenario"),
            "hours": summary.get("hours", 0),
            "baseline_cost_eur": summary.get("baseline_cost_eur"),
            "controlled_cost_eur": summary.get("controlled_cost_eur"),
            "estimated_savings_eur": summary.get("estimated_savings_eur"),
            "comfort_violations_hours": summary.get("comfort_violations_hours"),
            "controller": summary.get("controller"),
            "warning": "Synthetic rule-control comparison. Not a measured saving or MPC validation.",
        }


class MauoDataSharingStatus(_MauoSensor):
    _attr_name = "Data sharing status"

    @property
    def native_value(self):
        return "consented_for_manual_local_export" if self.data.get("data_consent", False) else "local_only"

    @property
    def extra_state_attributes(self):
        return {"automatic_upload": False, "consent_default": "off", "export_location": "Home Assistant config/mauo_exports"}
