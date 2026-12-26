"""Draw the backtest by year.   Run after backtest.py: python src/plot_backtest.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from backtest import OUT, ROOT

INK, MUTED = "#1f1f1f", "#6b6b6b"
BARS = [("simple_rule", "Noon and evening rule", "#f47230"),
        ("tool", "Our model (last 7 days' prices)", "#257de0"),
        ("best_possible", "Best possible (knows the future)", "#c4c4c4")]

daily = pd.read_csv(OUT)
year = daily["date"].str[:4]
table = daily.groupby(year)[[name for name, _, _ in BARS]].mean()
plt.rcParams.update({"font.size": 11, "text.color": INK, "xtick.color": INK, "ytick.color": MUTED})
fig, ax = plt.subplots(figsize=(10, 5.6))
for i, (name, label, colour) in enumerate(BARS):
    x = [n + (i - 1) * 0.27 for n in range(len(table))]
    ax.bar(x, table[name], width=0.25, color=colour, label=label)
    for a, value in zip(x, table[name]):
        ax.text(a, value + 150, f"{value / 1000:.1f}", ha="center", fontsize=9.5, color=INK)
labels = {"2022": "2022\n(from 8 Apr)", "2026": "2026\n(to 6 Nov)"}
ax.set_xticks(range(len(table)), [labels.get(y, y) for y in table.index])
ax.set_yticks(range(0, 16000, 5000), ["0", "5", "10", "15"])
ax.set_ylabel("Thousand Rs per day", color=MUTED)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.grid(axis="y", color="#e6e6e6")
ax.set_axisbelow(True)
ax.tick_params(length=0)
ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, frameon=False)
fig.suptitle("Our model beat the simple rule every year, but by less in 2026",
             x=0.01, ha="left", fontsize=13, fontweight="bold")
fig.text(0.01, 0.01, "Average profit per day for a 1 MW, 2-hour battery, before fees and battery wear. "
         "Prices: Indian Energy Exchange.", fontsize=9, color=MUTED)
fig.tight_layout(rect=(0, 0.03, 1, 0.98))
fig.savefig(ROOT / "results/backtest_by_year.png", dpi=150)
