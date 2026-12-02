"""MAUO operating mode selector."""
from homeassistant.components.select import SelectEntity
from .const import DOMAIN, MODES


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MauoModeSelect(hass, entry), MauoDataConsentSelect(hass, entry)], True)


class MauoModeSelect(SelectEntity):
    _attr_name = "Control mode"
    _attr_options = MODES
    _attr_has_entity_name = True

    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self._attr_unique_id = f"{entry.entry_id}_control_mode"
        self._attr_current_option = "shadow"

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option
        self.hass.data[DOMAIN][self.entry.entry_id]["mode"] = option
        self.async_write_ha_state()


class MauoDataConsentSelect(SelectEntity):
    _attr_name = "Training data sharing consent"
    _attr_options = ["not_shared", "share_on_request"]
    _attr_has_entity_name = True

    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self._attr_unique_id = f"{entry.entry_id}_data_consent"
        self._attr_current_option = "not_shared"

    async def async_select_option(self, option: str) -> None:
        consent = option == "share_on_request"
        data = self.hass.data[DOMAIN][self.entry.entry_id]
        data["data_consent"] = consent
        self._attr_current_option = option
        await data["store"].async_save({"history": data.get("history", []), "simulation_result": data.get("simulation_result"), "data_consent": consent})
        self.async_write_ha_state()
        self.hass.bus.async_fire(f"{DOMAIN}_data_consent_changed", {"consent": consent})
