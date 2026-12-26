"""Step 4: replay every past day, using only prices known at the time.

Bids for tomorrow close at noon today. Today's prices were published yesterday,
so when we plan day D we know every price up to and including day D-1.

Run:   python src/backtest.py        (takes a few minutes)
"""
import numpy as np
import pandas as pd
from battery_model import BLOCKS, Battery, money, plan_day
from load_prices import CLEAN, ROOT

DAYS_TO_AVERAGE = 7
OUT = ROOT / "results/backtest_daily.csv"
NAMES = {"simple_rule": "Noon and evening rule", "yesterday": "Model, yesterday's prices",
         "tool": "Model, last 7 days' average", "best_possible": "Best possible"}


def simple_rule(battery=Battery(), charge_from=12.0, sell_from=19.0):
    """The same plan every day: charge from noon until full, sell from 7 pm until empty."""
    energy_to_buy = battery.energy_mwh / battery.efficiency
    plan = pd.DataFrame({"block": BLOCKS})
    for column, start_hour, energy in (("buy_mw", charge_from, energy_to_buy),
                                       ("sell_mw", sell_from, battery.energy_mwh)):
        blocks_needed = energy / (battery.power_mw * 0.25)
        blocks_done = plan["block"] - 1 - start_hour * 4
        # 1 for a fully used block, a fraction for the last one, otherwise 0.
        share = (blocks_needed - blocks_done).clip(0, 1).where(blocks_done >= 0, 0)
        plan[column] = share * battery.power_mw
    return plan


def profit(plan, real_prices):
    """Plans are made with a forecast but always paid at the day's real prices."""
    spent, earned = money(plan, real_prices)
    return earned - spent


def run(battery=Battery()):
    # One row per day, one column per block.
    table = pd.read_csv(CLEAN).pivot(index="date", columns="block", values="price_rs_kwh")
    fixed = simple_rule(battery)
    rows = []
    for i in range(DAYS_TO_AVERAGE, len(table)):
        real = table.iloc[i].to_numpy()
        past = table.iloc[i - DAYS_TO_AVERAGE:i]          # stops before day i: no peeking
        rows.append({
            "date": table.index[i],
            "simple_rule": profit(fixed, real),
            "yesterday": profit(plan_day(past.iloc[-1].to_numpy(), battery), real),
            "tool": profit(plan_day(past.mean().to_numpy(), battery), real),
            "best_possible": profit(plan_day(real, battery), real),
        })
    return pd.DataFrame(rows)


def report(daily):
    names = list(NAMES)
    year = daily["date"].str[:4]
    table = daily.groupby(year)[names].mean()
    table.loc["All"] = daily[names].mean()
    table["tool_vs_rule_%"] = (table["tool"] / table["simple_rule"] - 1) * 100
    table["tool_%_of_best"] = table["tool"] / table["best_possible"] * 100
    print("Average profit per day in Rs, for 1 MW / 2 MWh, before fees and wear")
    print(table.round(1).to_string())

    extra = daily["tool"] - daily["simple_rule"]
    print(f"\nTool beat the rule on {(extra > 0.5).sum()} of {len(daily)} days, "
          f"lost to it on {(extra < -0.5).sum()}")
    print("Days that lost money:", {n: int((daily[n] < 0).sum()) for n in names})

    # Could the difference be luck? Re-draw whole weeks at random, 5,000 times,
    # and see how much the average difference moves.
    weeks = extra.groupby(np.arange(len(extra)) // 7).mean().iloc[:len(extra) // 7].to_numpy()
    draws = np.random.default_rng(0).choice(weeks, (5000, len(weeks))).mean(axis=1)
    low, high = np.percentile(draws, [2.5, 97.5])
    print(f"Tool minus rule: Rs {extra.mean():,.0f} a day (95% range Rs {low:,.0f} to {high:,.0f})")


if __name__ == "__main__":
    daily = run()
    OUT.parent.mkdir(exist_ok=True)
    daily.round(2).to_csv(OUT, index=False)
    print("Saved", OUT.relative_to(ROOT), "\n")
    report(daily)
