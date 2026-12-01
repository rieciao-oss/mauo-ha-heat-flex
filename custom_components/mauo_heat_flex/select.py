"""MAUO operating mode selector."""
from homeassistant.components.select import SelectEntity
from .const import DOMAIN, MODES


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MauoModeSelect(hass, entry)], True)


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
