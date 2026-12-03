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
            self.context[CONF_ASSET_TYPE] = user_input[CONF_ASSET_TYPE]
            if user_input.get(CONF_ASSET_TYPE) == "gas_boiler_simulation":
                return await self.async_step_gas_boiler()
            return await self.async_step_heat_pump()
        schema = vol.Schema({
            vol.Required(CONF_ASSET_TYPE, default="gas_boiler_simulation"): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=ASSET_TYPES,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_ASSET_TYPE,
                )
            )
        })
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_heat_pump(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="MAUO Heat Flex", data={**user_input, CONF_ASSET_TYPE: "heat_pump"})
        schema = vol.Schema({
            vol.Required(CONF_HEAT_PUMP): selector.EntitySelector(selector.EntitySelectorConfig(domain="climate")),
            vol.Required(CONF_ROOM_TEMPERATURE): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="temperature")),
            vol.Optional(CONF_POWER): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="power")),
            vol.Optional(CONF_PRICE): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
        })
        return self.async_show_form(step_id="heat_pump", data_schema=schema)

    async def async_step_gas_boiler(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="MAUO Gas Boiler Simulation", data={**user_input, CONF_ASSET_TYPE: "gas_boiler_simulation"})
        schema = vol.Schema({vol.Optional("comfort_setpoint", default=20.5): vol.Coerce(float), vol.Optional("gas_price_eur_kwh", default=0.11): vol.Coerce(float)})
        return self.async_show_form(step_id="gas_boiler", data_schema=schema)


class MauoOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({vol.Optional("comfort_setpoint", default=20.5): vol.Coerce(float)}))
