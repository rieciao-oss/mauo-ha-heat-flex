"""Local gas-boiler simulator for a first German pilot without a heat pump."""
from __future__ import annotations


def simulate_gas_boiler_step(outdoor_c: float, room_c: float, setpoint_c: float, gas_price_eur_kwh: float = 0.11, boiler_efficiency: float = 0.92) -> dict[str, float | str]:
    heat_demand_kw = max(0.0, min(8.0, (setpoint_c - room_c) * 2.2 + max(0.0, 12.0 - outdoor_c) * 0.15))
    gas_input_kw = heat_demand_kw / boiler_efficiency
    return {"asset_type": "gas_boiler_simulation", "heat_demand_kw": round(heat_demand_kw, 3), "gas_input_kw": round(gas_input_kw, 3), "estimated_cost_eur": round(gas_input_kw * gas_price_eur_kwh, 4), "control_mode": "shadow_only"}
