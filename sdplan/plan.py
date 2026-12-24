"""Recompute every published number from data/. Run: python -m sdplan.plan"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .forecast import backtest, load_hourly, mean_all
from .staffing import agents_needed, annual_cost, service_level

ROOT = Path(__file__).resolve().parent.parent
A = dict(aht_min=12, target_s=60, target=0.80)
OPEN, CLOSE = 7, 19                         # staffed 07:00-19:00, Monday to Friday


def roster(week, **a):
    a = {**A, **a}
    return [[agents_needed(week[d][h], **a) for h in range(OPEN, CLOSE)] for d in range(5)]


def compute():
    hourly = load_hourly(ROOT / "data" / "arrivals.csv")
    bt = backtest(hourly)
    score = bt.groupby("model")[["wape_daily", "wape_hourly"]].mean().round(3).sort_values("wape_daily")
    week = mean_all(hourly.values).reshape(7, 24)      # best daily error in the backtest
    need = roster(week)
    hours = int(np.sum(need))
    flat = max(max(r) for r in need)
    fte, cost = annual_cost(hours)
    fte_flat, cost_flat = annual_cost(flat * (CLOSE - OPEN) * 5)
    sens = {f"{m} min": dict(zip(("fte", "cost"), (round(v, 1) for v in annual_cost(int(np.sum(roster(week, aht_min=m)))))))
            for m in (8, 12, 16)}
    # Monday 09:00 with one agent short
    mon9, n = week[0][9], need[0][9 - OPEN]
    short = {k: round(service_level(k, mon9, A["aht_min"], A["target_s"]), 3) for k in (n, n - 1, n - 2)}
    r = pd.read_csv(ROOT / "data" / "by_reassignment.csv", dtype={"reassignments": str})
    one, many = r[r.reassignments == "1"].iloc[0], r[~r.reassignments.isin(["0", "1"])]
    total = r.incidents.sum()
    met = (r.incidents * r.sla_met).sum()
    gain = 0.5 * (many.incidents * (one.sla_met - many.sla_met)).sum()
    out = {
        "weeks": len(hourly) // 168, "incidents": int(hourly.sum()),
        "forecast_error": score.to_dict("index"),
        "forecast_week_total": round(float(week.sum())),
        "share_of_demand_in_staffed_hours": round(float(week[:5, OPEN:CLOSE].sum() / week.sum()), 3),
        "monday_9am": {"incidents_per_hour": round(float(mon9), 1), "agents": n, "service_level_by_agents": short},
        "agent_hours_per_week": hours, "fte": round(fte, 1), "annual_cost": round(cost, -3),
        "flat_roster": {"agents": flat, "fte": round(fte_flat, 1), "annual_cost": round(cost_flat, -3)},
        "handling_time_sensitivity": sens,
        "sla_today": round(met / total, 3), "sla_if_half_of_2plus_became_1": round((met + gain) / total, 3),
    }
    return out, bt, week, need


if __name__ == "__main__":
    from .export import charts, workbook
    out, bt, week, need = compute()
    (ROOT / "outputs").mkdir(exist_ok=True)
    (ROOT / "outputs" / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    bt.round(3).to_csv(ROOT / "outputs" / "backtest.csv", index=False)
    workbook(ROOT / "outputs" / "capacity-plan.xlsx", week, need)
    charts(ROOT / "outputs", week, need)
    print(json.dumps(out, indent=2))
