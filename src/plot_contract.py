"""Draw trading against the contract. Run after trade_or_contract.py."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from load_prices import ROOT
from trade_or_contract import contract

INK, MUTED, BLUE, ORANGE = "#1f1f1f", "#6b6b6b", "#257de0", "#f47230"
data = pd.read_csv(ROOT / "results/trading_after_costs.csv")
data = data[data["plan"] == "up to two rounds a day"]
low, high = contract()["net"], contract(rounds_used=1)["net"]

plt.rcParams.update({"font.size": 11, "text.color": INK, "xtick.color": INK, "ytick.color": MUTED})
fig, ax = plt.subplots(figsize=(10, 5.6))
x = range(len(data))
ax.bar(x, data["net"], width=0.45, color=BLUE)
for i, value in zip(x, data["net"]):
    ax.text(i, value + 0.6, f"{value:.1f}", ha="center", fontweight="bold")
ax.axhspan(low, high, color=ORANGE, alpha=0.3, linewidth=0)
for y in (low, high):
    ax.axhline(y, color=ORANGE, linewidth=2)
ax.text(3.42, high, f"{high:.1f}  Contract, if the\n        buyer uses one\n        round a day", va="center")
ax.text(3.42, low, f"{low:.1f}  Contract, if the\n        buyer uses two\n        rounds a day", va="center")
ax.set_xlim(-0.5, 3.36)
ax.set_ylim(0, 48)
ax.set_xticks(list(x), [f"Nov {int(e[:4]) - 1} to\nNov {e[:4]}" for e in data["12 months to"]])
ax.set_ylabel("Rs lakh per MW per year", color=MUTED)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.grid(axis="y", color="#e6e6e6")
ax.set_axisbelow(True)
ax.tick_params(length=0)
fig.suptitle("Trading (blue bars) would have beaten the 2026 contract offer (orange) in all four years",
             x=0.01, ha="left", fontsize=13, fontweight="bold")
fig.text(0.01, 0.01, "2-hour battery, after fees, network charges, losses and battery wear. Before running costs and "
         "the cost of the battery, assumed the same either way.", fontsize=9, color=MUTED)
fig.subplots_adjust(left=0.07, right=0.82, top=0.9, bottom=0.17)
fig.savefig(ROOT / "results/trade_or_contract.png", dpi=150)
