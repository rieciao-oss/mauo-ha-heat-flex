"""MAUO Heat Flex Home Assistant integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from pathlib import Path
import json
from datetime import datetime, timezone

from .const import DOMAIN
from .engine_client import build_shadow_snapshot, summarize_baseline
from .simulation import simulate_seven_days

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

    async def handle_simulate_week(call):
        entry_id = call.data.get("entry_id")
        if entry_id not in hass.data[DOMAIN]:
            return
        data = hass.data[DOMAIN][entry_id]
        result = simulate_seven_days(seed=int(call.data.get("seed", 20261201)), gas_price_eur_kwh=float(data.get("gas_price_eur_kwh", 0.11)))
        data["simulation_result"] = result
        await data["store"].async_save({"history": data.get("history", []), "simulation_result": result, "data_consent": data.get("data_consent", False)})
        hass.bus.async_fire(f"{DOMAIN}_simulation_result", result["summary"])

    async def handle_export_training_data(call):
        entry_id = call.data.get("entry_id")
        if entry_id not in hass.data[DOMAIN]:
            return
        data = hass.data[DOMAIN][entry_id]
        if not data.get("data_consent", False):
            hass.bus.async_fire(f"{DOMAIN}_export_blocked", {"reason": "user_consent_required", "entry_id": entry_id})
            return
        payload = {"format": "mauo_training_export_v1", "created_at": datetime.now(timezone.utc).isoformat(), "source": "user_requested_local_export", "history": data.get("history", []), "simulation_summary": (data.get("simulation_result") or {}).get("summary")}
        export_dir = Path(hass.config.path("mauo_exports"))
        await hass.async_add_executor_job(export_dir.mkdir, 0o700, True, True)
        export_path = export_dir / f"mauo_training_{entry_id}.json"
        await hass.async_add_executor_job(export_path.write_text, json.dumps(payload, indent=2), "utf-8")
        hass.bus.async_fire(f"{DOMAIN}_training_export_ready", {"path": str(export_path), "entry_id": entry_id})

    hass.services.async_register(DOMAIN, "run_shadow_control", handle_shadow_service)
    hass.services.async_register(DOMAIN, "simulate_seven_days", handle_simulate_week)
    hass.services.async_register(DOMAIN, "export_training_data", handle_export_training_data)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.json")
    stored = await store.async_load() or {"history": [], "data_consent": False}
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {**entry.data, "mode": "shadow", "store": store, "history": stored.get("history", []), "simulation_result": stored.get("simulation_result"), "data_consent": stored.get("data_consent", False)}
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded
