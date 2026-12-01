"""MAUO Heat Flex Home Assistant integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .engine_client import build_shadow_snapshot, summarize_baseline

PLATFORMS = ["sensor", "select", "button"]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data.setdefault(DOMAIN, {})
    async def handle_shadow_service(call):
        entry_id = call.data.get("entry_id")
        if entry_id not in hass.data[DOMAIN]:
            return
        snapshot = build_shadow_snapshot(hass, hass.data[DOMAIN][entry_id])
        hass.data[DOMAIN][entry_id]["last_shadow_snapshot"] = snapshot
        history = hass.data[DOMAIN][entry_id].setdefault("history", [])
        history.append(snapshot)
        hass.data[DOMAIN][entry_id]["history"] = history[-168:]
        await hass.data[DOMAIN][entry_id]["store"].async_save({"history": hass.data[DOMAIN][entry_id]["history"]})
        hass.data[DOMAIN][entry_id]["baseline_summary"] = summarize_baseline(hass.data[DOMAIN][entry_id]["history"])
        hass.bus.async_fire(f"{DOMAIN}_shadow_result", snapshot)

    hass.services.async_register(DOMAIN, "run_shadow_control", handle_shadow_service)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.json")
    stored = await store.async_load() or {"history": []}
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {**entry.data, "mode": "shadow", "store": store, "history": stored.get("history", [])}
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded
