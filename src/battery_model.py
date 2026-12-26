"""Step 3: choose when a battery should charge and when it should sell.

This is a linear programme: we describe the battery's limits and the profit
as equations, and a solver finds the choice with the highest profit.

Run:   python src/battery_model.py 2026-11-06
Needs: pip install -r requirements.txt
"""
import sys
from dataclasses import dataclass

import pandas as pd
import pulp
from load_prices import CLEAN

HOURS = 0.25                 # one block is a quarter of an hour
BLOCKS = range(1, 97)


@dataclass
class Battery:
    power_mw: float = 1.0       # the fastest it can charge or sell
    energy_mwh: float = 2.0     # the most it can sell from full: 2 hours at 1 MW
    efficiency: float = 0.85    # buy 1 unit, get 0.85 back (assumed)
    max_cycles: float = 1.0     # full charge-and-sell rounds allowed per day


def plan_day(prices, battery=Battery(), cost_per_kwh_sold=0.0, cost_per_kwh_bought=0.0):
    """prices: 96 prices in Rs/kWh. Returns a table with the plan for each block."""
    price = dict(zip(BLOCKS, prices, strict=True))
    model = pulp.LpProblem("battery_day", pulp.LpMaximize)

    # What the solver may choose: how many MW to buy and to sell in each block.
    # Neither can go below 0 or above the battery's power.
    buy = {t: model.add_variable(f"buy_{t}", 0, battery.power_mw) for t in BLOCKS}
    sell = {t: model.add_variable(f"sell_{t}", 0, battery.power_mw) for t in BLOCKS}
    # Energy in the battery at the end of each block: never below empty or above full.
    stored = {t: model.add_variable(f"stored_{t}", 0, battery.energy_mwh) for t in BLOCKS}

    # Goal: money from selling, minus money spent buying, minus running costs.
    # MW x hours = MWh, and 1 MWh = 1000 kWh.
    # Many evening blocks share the same ceiling price. The tiny "wait" amount
    # breaks those ties by selling earlier. It is worth less than 1 rupee a day.
    wait = 0.000001
    model += pulp.lpSum(
        ((price[t] - cost_per_kwh_sold - wait * t) * sell[t]
         - (price[t] + cost_per_kwh_bought) * buy[t]) * HOURS * 1000 for t in BLOCKS)

    # Rule 1: stored now = stored before + energy put in - energy taken out.
    # The day starts empty. The loss is taken when charging.
    for t in BLOCKS:
        before = stored[t - 1] if t > 1 else 0
        model += stored[t] == before + (battery.efficiency * buy[t] - sell[t]) * HOURS

    # Rule 2: do not sell more than the allowed number of full rounds in a day.
    model += pulp.lpSum(sell[t] * HOURS for t in BLOCKS) <= battery.max_cycles * battery.energy_mwh

    result = model.solve(pulp.HiGHS(msg=False))
    if result.status.name != "Optimal":
        raise RuntimeError("The solver did not find an answer")
    return pd.DataFrame({
        "block": BLOCKS,
        "price_rs_kwh": [price[t] for t in BLOCKS],
        "buy_mw": [buy[t].value() for t in BLOCKS],
        "sell_mw": [sell[t].value() for t in BLOCKS],
        "stored_mwh": [stored[t].value() for t in BLOCKS],
    }).round(6).replace(-0.0, 0.0)


def money(plan, prices=None):
    """Rupees spent and earned. Give other prices to see what a plan really earned."""
    p = plan["price_rs_kwh"].to_numpy() if prices is None else prices
    spent = (plan["buy_mw"] * p).sum() * HOURS * 1000
    earned = (plan["sell_mw"] * p).sum() * HOURS * 1000
    return spent, earned


def load_day(day):
    prices = pd.read_csv(CLEAN)
    one = prices[prices["date"] == day].sort_values("block")
    if len(one) != 96:
        raise SystemExit(f"No full day of prices for {day}")
    return one


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-11-06"
    one = load_day(day)
    plan = plan_day(one["price_rs_kwh"].to_numpy())
    plan.insert(1, "start_time", one["start_time"].to_numpy())
    busy = plan[(plan["buy_mw"] > 0) | (plan["sell_mw"] > 0)]
    print(busy.to_string(index=False))
    spent, earned = money(plan)
    print(f"\n{day}: spent Rs {spent:,.0f}, earned Rs {earned:,.0f}, "
          f"left over Rs {earned - spent:,.0f} (before fees and battery wear)")
