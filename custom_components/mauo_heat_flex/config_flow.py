"""Config flow for selecting existing Home Assistant entities."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import ASSET_TYPES, CONF_ASSET_TYPE, CONF_HEAT_PUMP, CONF_POWER, CONF_PRICE, CONF_ROOM_TEMPERATURE, DOMAIN


class MauoHeatFlexConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MauoOptionsFlow()

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="MAUO Heat Flex", data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_ASSET_TYPE, default="heat_pump"): vol.In(ASSET_TYPES),
            vol.Required(CONF_HEAT_PUMP): selector.EntitySelector(selector.EntitySelectorConfig(domain="climate")),
            vol.Required(CONF_ROOM_TEMPERATURE): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="temperature")),
            vol.Optional(CONF_POWER): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="power")),
            vol.Optional(CONF_PRICE): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
        })
        return self.async_show_form(step_id="user", data_schema=schema)


class MauoOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({vol.Optional("comfort_setpoint", default=20.5): vol.Coerce(float)}))
