"""Local shadow-control boundary for the Home Assistant integration."""
from __future__ import annotations

from typing import Any
from datetime import datetime, timezone
from .simulation import simulate_gas_boiler_step


def build_shadow_snapshot(hass, data: dict[str, Any]) -> dict[str, Any]:
    room = hass.states.get(data.get("room_temperature_entity"))
    power = hass.states.get(data.get("power_entity"))
    price = hass.states.get(data.get("price_entity"))
    try:
        room_temperature = float(room.state) if room else None
    except (TypeError, ValueError):
        room_temperature = None
    try:
        power_kw = float(power.state) if power else None
        if power_kw is not None and power_kw > 100:
            power_kw /= 1000
    except (TypeError, ValueError):
        power_kw = None
    try:
        price_eur_mwh = float(price.state) if price else None
    except (TypeError, ValueError):
        price_eur_mwh = None
    setpoint = float(data.get("comfort_setpoint", 20.5))
    gap = round(max(0.0, setpoint - room_temperature), 2) if room_temperature is not None else None
    if data.get("asset_type") == "gas_boiler_simulation":
        simulated = simulate_gas_boiler_step(4.0, room_temperature or setpoint, setpoint)
        return {"timestamp": datetime.now(timezone.utc).isoformat(), "mode": "shadow", "asset_type": "gas_boiler_simulation", "room_temperature_c": room_temperature, "comfort_setpoint_c": setpoint, "comfort_gap_c": gap, "power_kw": simulated["gas_input_kw"], "price_eur_mwh": None, "estimated_cost_eur": simulated["estimated_cost_eur"], "estimated_shadow_power_kw": simulated["gas_input_kw"], "estimated_shadow_cost_eur": simulated["estimated_cost_eur"], "write_enabled": False, "control_mode": "shadow_only"}
    cost_eur = round(power_kw * price_eur_mwh / 1000, 4) if power_kw is not None and price_eur_mwh is not None else None
    shadow_factor = 0.85 if price_eur_mwh is not None and price_eur_mwh > 120 else 1.0
    shadow_power_kw = round(power_kw * shadow_factor, 4) if power_kw is not None else None
    shadow_cost_eur = round(shadow_power_kw * price_eur_mwh / 1000, 4) if shadow_power_kw is not None and price_eur_mwh is not None else None
    return {"timestamp": datetime.now(timezone.utc).isoformat(), "mode": data.get("mode", "shadow"), "room_temperature_c": room_temperature, "comfort_setpoint_c": setpoint, "comfort_gap_c": gap, "power_kw": power_kw, "price_eur_mwh": price_eur_mwh, "estimated_cost_eur": cost_eur, "estimated_shadow_power_kw": shadow_power_kw, "estimated_shadow_cost_eur": shadow_cost_eur, "write_enabled": False}


def summarize_baseline(history: list[dict[str, Any]]) -> dict[str, Any]:
    powers = [item["power_kw"] for item in history if isinstance(item.get("power_kw"), (int, float))]
    gaps = [item["comfort_gap_c"] for item in history if isinstance(item.get("comfort_gap_c"), (int, float))]
    costs = [item["estimated_cost_eur"] for item in history if isinstance(item.get("estimated_cost_eur"), (int, float))]
    shadow_costs = [item["estimated_shadow_cost_eur"] for item in history if isinstance(item.get("estimated_shadow_cost_eur"), (int, float))]
    total_cost = round(sum(costs), 4) if costs else None
    total_shadow = round(sum(shadow_costs), 4) if shadow_costs else None
    return {"samples": len(history), "average_power_kw": round(sum(powers) / len(powers), 3) if powers else None, "average_comfort_gap_c": round(sum(gaps) / len(gaps), 3) if gaps else None, "estimated_cost_eur": total_cost, "estimated_shadow_cost_eur": total_shadow, "estimated_savings_eur": round(total_cost - total_shadow, 4) if total_cost is not None and total_shadow is not None else None, "ready_for_shadow_review": len(history) >= 24}
