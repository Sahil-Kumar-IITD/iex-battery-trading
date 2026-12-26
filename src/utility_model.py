"""Step 7b: how much power should a utility book in advance?

The utility can sign a coal contract (pay a fixed charge all year, then fuel for what it
uses) or buy on the exchange. The catch: when the exchange price hits the ceiling, only part
of each bid is filled, so power bought there may not arrive.

Run:   python src/utility_model.py      (after load_prices.py and load_demand.py)
"""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
import pulp
import costs
from load_demand import DEMAND
from load_prices import CLEAN, ROOT

HOURS = 0.25


@dataclass
class Case:
    fixed: float = costs.COAL_FIXED          # Rs per kWh the contract keeps ready
    fuel: float = costs.COAL_FUEL            # Rs per kWh taken
    unserved_limit: float = costs.UNSERVED_LIMIT
    found_elsewhere: float = 0.0             # share of unfilled bids bought in another market


def match(prices, demand, start, demand_change=None):
    """Put 12 months of prices next to the same calendar days of demand, block by block."""
    start = pd.Timestamp(start)
    year = prices[(prices["date"] >= start) & (prices["date"] < start + pd.DateOffset(years=1))].copy()
    year = year[~((year["date"].dt.month == 2) & (year["date"].dt.day == 29))]     # no demand for 29 Feb
    year["key"] = year["date"].dt.strftime("%m-%d ") + year["start_time"].str[:2]
    hourly = demand.copy()
    if demand_change is not None:
        months, factor = demand_change
        hourly.loc[hourly.index.month.isin(months), "demand_mw"] *= factor
        hourly["needed_mw"] = (hourly["demand_mw"] - hourly["solar_mw"] - hourly["wind_mw"]).clip(lower=0)
    hourly["key"] = hourly.index.strftime("%m-%d %H")
    out = year.merge(hourly, on="key", validate="many_to_one")
    assert len(out) == 365 * 96
    # Below the ceiling, a bid at the ceiling price is filled in full. At the ceiling, buyers
    # share what there is: we use the part of all bids that was filled.
    out["fill"] = np.where(out["at_ceiling"], (out["cleared_mw"] / out["buy_bid_mw"]).clip(upper=1), 1.0)
    # The buyer also pays fees and the network charge, and must buy extra to cover network losses.
    out["exchange_cost"] = ((out["price_rs_kwh"] + costs.EXCHANGE_FEE + costs.GRID_OPERATOR_FEE
                             + costs.NETWORK_CHARGE) / (1 - costs.NETWORK_LOSS))
    return out


def choose(year, case=Case()):
    """Linear programme: the contract size (MW) with the lowest yearly cost, within the limit."""
    need = year["needed_mw"].to_numpy()
    cost = year["exchange_cost"].to_numpy()
    fill = _fill(year, case)
    n = range(len(year))
    model = pulp.LpProblem("utility_year", pulp.LpMinimize)
    booked = model.add_variable("booked", 0, None)
    # Contract power used in each block: no more than what is needed, or than what is booked.
    used = [model.add_variable(f"used_{t}", 0, need[t]) for t in n]
    for t in n:
        model += used[t] <= booked
    # The rest is bid for on the exchange, and only the filled part arrives and is paid for.
    model += (case.fixed * booked * len(year)
              + pulp.lpSum(case.fuel * used[t] + cost[t] * fill[t] * (need[t] - used[t]) for t in n))
    short = pulp.lpSum((1 - fill[t]) * (need[t] - used[t]) for t in n if fill[t] < 1)
    model += short <= case.unserved_limit * year["demand_mw"].sum()
    result = model.solve(pulp.HiGHS(msg=False))
    if result.status.name != "Optimal":
        raise RuntimeError("The solver did not find an answer")
    return booked.value()


def _fill(year, case):
    fill = year["fill"].to_numpy()
    return fill + case.found_elsewhere * (1 - fill)


def replay(year, booked, case=Case()):
    """One year with a given contract size. In each block the utility knows only its own costs:
    it uses the contract first, unless the exchange is cheaper and will fill the bid in full."""
    need, fill, price = year["needed_mw"].to_numpy(), _fill(year, case), year["exchange_cost"].to_numpy()
    used = np.where((fill < 1) | (price > case.fuel), np.minimum(need, booked), 0)
    bid = need - used
    bought, short = bid * fill, bid * (1 - fill)
    to_crore = HOURS * 1000 / 1e7                             # MW for one block x Rs/kWh -> Rs crore
    fixed = case.fixed * booked * len(year) * to_crore
    fuel = case.fuel * used.sum() * to_crore
    exchange = (price * bought).sum() * to_crore
    demand = year["demand_mw"].sum()
    # What-if: contract power that is not needed is sold on the exchange, when that beats its fuel cost.
    margin = year["price_rs_kwh"].to_numpy() - costs.EXCHANGE_FEE - costs.GRID_OPERATOR_FEE - case.fuel
    resale = ((booked - used) * np.clip(margin, 0, None)).sum() * to_crore
    return {"booked_mw": booked, "fixed": fixed, "fuel": fuel, "exchange": exchange,
            "total": fixed + fuel + exchange, "resale": resale,
            "rs_per_kwh": (fixed + fuel + exchange) / ((used + bought).sum() * to_crore),
            "exchange_share_pct": 100 * bought.sum() / demand,
            "contract_used_pct": 100 * used.sum() / (booked * len(year)) if booked else np.nan,
            "unserved_pct": 100 * short.sum() / demand,
            "short_hours": (short > 0.01 * need).sum() * HOURS,
            "worst_short_mw": short.max()}


def load():
    prices = pd.read_csv(CLEAN, parse_dates=["date"])
    demand = pd.read_csv(DEMAND, index_col="hour_start", parse_dates=True)
    return prices, demand


YEARS = {"Apr 2022 to Mar 2023": "2022-04-01", "Apr 2023 to Mar 2024": "2023-04-01",
         "Apr 2024 to Mar 2025": "2024-04-01", "Apr 2025 to Mar 2026": "2025-04-01",
         "Nov 2025 to Nov 2026": "2025-11-07"}
PLAN_YEAR = "Apr 2024 to Mar 2025"            # the demand is from this year too

if __name__ == "__main__":
    prices, demand = load()
    years = {name: match(prices, demand, start) for name, start in YEARS.items()}
    plan = years[PLAN_YEAR]
    pd.options.display.width = 200

    # A planner who believes the exchange always delivers:
    trusting = choose(plan.assign(fill=1.0))
    booked = choose(plan)
    peak = plan["needed_mw"].max()
    print(f"Highest need after solar and wind: {peak:,.0f} MW")
    print(f"Book, if every bid were filled:    {trusting:,.0f} MW")
    print(f"Book, with real fill rates:        {booked:,.0f} MW ({100 * booked / peak:.0f}% of the highest need)\n")

    sizes = sorted({0.0, *np.arange(100, 1001, 50.0), booked, peak})
    curve = pd.DataFrame([replay(plan, mw) for mw in sizes])
    curve.round(3).to_csv(ROOT / "results/utility_sizes.csv", index=False)
    print(f"{PLAN_YEAR}, Rs crore\n" + curve.round(2).to_string(index=False))

    tests = []
    for name, year in years.items():
        tests.append({"test": name, "best_mw": choose(year), **replay(year, booked)})
    heat = match(prices, demand, YEARS[PLAN_YEAR], ([4, 5, 6], 1.10))
    tests.append({"test": "Heatwave: 10% more demand, Apr to Jun", "best_mw": choose(heat), **replay(heat, booked)})
    tests = pd.DataFrame(tests)
    tests.round(3).to_csv(ROOT / "results/utility_tests.csv", index=False)
    print(f"\nThe same {booked:,.0f} MW in other years\n" + tests.round(2).to_string(index=False))

    base = Case()
    what_if = {"main case": base,
               "contract 10% cheaper (fixed charge)": replace(base, fixed=base.fixed * 0.9),
               "contract 10% dearer (fixed charge)": replace(base, fixed=base.fixed * 1.1),
               "half of unfilled bids found elsewhere": replace(base, found_elsewhere=0.5),
               "allow 1% unserved": replace(base, unserved_limit=0.01),
               "allow 5% unserved": replace(base, unserved_limit=0.05)}
    rows = []
    for name, case in what_if.items():
        size = choose(plan, case)
        rows.append({"what if": name, **replay(plan, size, case)})
    rows = pd.DataFrame(rows)
    rows.round(3).to_csv(ROOT / "results/utility_what_if.csv", index=False)
    print("\nWHAT IF?\n" + rows.round(2).to_string(index=False))
