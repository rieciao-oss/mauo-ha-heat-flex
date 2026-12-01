"""Local gas-boiler simulator for a first German pilot without a heat pump."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
import random
import math


def simulate_gas_boiler_step(outdoor_c: float, room_c: float, setpoint_c: float, gas_price_eur_kwh: float = 0.11, boiler_efficiency: float = 0.92) -> dict[str, float | str]:
    heat_demand_kw = max(0.0, min(8.0, (setpoint_c - room_c) * 2.2 + max(0.0, 12.0 - outdoor_c) * 0.15))
    gas_input_kw = heat_demand_kw / boiler_efficiency
    return {"asset_type": "gas_boiler_simulation", "heat_demand_kw": round(heat_demand_kw, 3), "gas_input_kw": round(gas_input_kw, 3), "estimated_cost_eur": round(gas_input_kw * gas_price_eur_kwh, 4), "control_mode": "shadow_only"}


def simulate_seven_days(seed: int = 20261201, start: datetime | None = None, gas_price_eur_kwh: float = 0.11) -> dict:
    """Generate 168 hourly synthetic boiler observations and a fair rule-control comparison."""
    rng = random.Random(seed)
    start = start or datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) - timedelta(days=7)
    room_baseline = 20.0
    room_controlled = 20.0
    baseline_cost = controlled_cost = comfort_violations = 0.0
    samples = []
    for hour in range(168):
        stamp = start + timedelta(hours=hour)
        outdoor = 5.0 + 5.0 * math.sin((hour % 24 - 8) * math.pi / 12) + rng.uniform(-1.2, 1.2)
        price = 0.075 + 0.06 * (1 + math.sin((hour % 24 - 18) * math.pi / 12)) + rng.uniform(-0.012, 0.012)
        price = max(0.025, price)
        baseline = simulate_gas_boiler_step(outdoor, room_baseline, 20.5, gas_price_eur_kwh)
        # Control preheats only in a low-price window, then allows a small comfort band.
        controlled_setpoint = 21.0 if price < 0.075 else 20.3
        controlled = simulate_gas_boiler_step(outdoor, room_controlled, controlled_setpoint, gas_price_eur_kwh)
        baseline_input = float(baseline["gas_input_kw"])
        controlled_input = float(controlled["gas_input_kw"])
        baseline_cost += baseline_input * price
        controlled_cost += controlled_input * price
        room_baseline = max(17.0, min(22.0, room_baseline + (baseline_input * 0.11) - max(0, 20.5 - outdoor) * 0.018 - 0.08))
        room_controlled = max(17.0, min(22.0, room_controlled + (controlled_input * 0.11) - max(0, 20.5 - outdoor) * 0.018 - 0.08))
        if room_controlled < 19.0:
            comfort_violations += 1
        samples.append({"timestamp": stamp.isoformat(), "outdoor_c": round(outdoor, 2), "price_eur_kwh": round(price, 4), "room_baseline_c": round(room_baseline, 2), "room_controlled_c": round(room_controlled, 2), "baseline_gas_kw": round(baseline_input, 3), "controlled_gas_kw": round(controlled_input, 3), "baseline_cost_eur": round(baseline_input * price, 4), "controlled_cost_eur": round(controlled_input * price, 4), "source": "simulated"})
    return {"scenario": "synthetic_gas_boiler_7d", "source": "simulated", "seed": seed, "samples": samples, "summary": {"hours": len(samples), "baseline_cost_eur": round(baseline_cost, 2), "controlled_cost_eur": round(controlled_cost, 2), "estimated_savings_eur": round(baseline_cost - controlled_cost, 2), "comfort_violations_hours": int(comfort_violations), "controller": "rule_based_shadow_comparison"}}
