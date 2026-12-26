"""Draw one day's plan.   Run: python src/plot_day.py 2026-11-06"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from battery_model import load_day, money, plan_day
from load_prices import ROOT

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b", "#e6e6e6"


def draw(day):
    one = load_day(day)
    plan = plan_day(one["price_rs_kwh"].to_numpy())
    spent, earned = money(plan)
    left = [(b - 1) / 4 for b in plan["block"]]           # hour at which each block starts

    plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, (top, low) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True, height_ratios=[2.2, 1])
    colours = [BLUE if b > 0 else ORANGE if s > 0 else "#d4d4d4"
               for b, s in zip(plan["buy_mw"], plan["sell_mw"])]
    top.bar(left, plan["price_rs_kwh"], width=0.19, align="edge", color=colours)
    top.set_ylabel("Price, Rs per kWh")
    top.set_ylim(0, 11.5)
    top.legend(handles=[Patch(color=BLUE, label="Charge (buy)"), Patch(color=ORANGE, label="Sell"),
                        Patch(color="#d4d4d4", label="Do nothing")],
               loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, frameon=False)
    edges = [0] + [x + 0.25 for x in left]
    level = [0] + list(plan["stored_mwh"])
    low.plot(edges, level, color=INK, linewidth=2)
    low.fill_between(edges, level, color="#ececec")
    low.set_ylabel("Energy stored, MWh")
    low.set_ylim(0, 2.3)
    low.set_xlabel("Time of day")
    low.set_xticks(range(0, 25, 3), [f"{h:02d}:00" for h in range(0, 25, 3)])
    low.set_xlim(0, 24)
    for ax in (top, low):
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    date = f"{int(day[8:])} {['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(day[5:7]) - 1]} {day[:4]}"
    fig.suptitle(f"Best plan for a 1 MW, 2-hour battery on {date}: "
                 f"spend Rs {spent:,.0f}, earn Rs {earned:,.0f}",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.01, "Prices: Indian Energy Exchange. Uses the day's real prices, known only afterwards. "
             "Before fees and battery wear.", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.98))
    out = ROOT / f"results/plan_{day}.png"
    fig.savefig(out, dpi=150)
    print("Saved", out.relative_to(ROOT))


if __name__ == "__main__":
    draw(sys.argv[1] if len(sys.argv) > 1 else "2026-11-06")
