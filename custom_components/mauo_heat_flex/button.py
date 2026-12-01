"""Buttons for safe, read-only MAUO actions."""
from homeassistant.components.button import ButtonEntity
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MauoShadowButton(hass, entry)], True)


class MauoShadowButton(ButtonEntity):
    _attr_name = "Run shadow control"
    _attr_has_entity_name = True

    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self._attr_unique_id = f"{entry.entry_id}_run_shadow_control"

    async def async_press(self):
        await self.hass.services.async_call(DOMAIN, "run_shadow_control", {"entry_id": self.entry.entry_id}, blocking=True)
