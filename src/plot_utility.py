"""Draw cost and shortage for each contract size. Run after utility_model.py."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from load_prices import ROOT

INK, MUTED, BLUE, ORANGE = "#1f1f1f", "#6b6b6b", "#257de0", "#f47230"
sizes = pd.read_csv(ROOT / "results/utility_sizes.csv")
chosen = pd.read_csv(ROOT / "results/utility_what_if.csv").iloc[0]
mw = chosen["booked_mw"]
none = sizes.iloc[0]
sizes = sizes[sizes["booked_mw"] <= 900]

plt.rcParams.update({"font.size": 11, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED})
fig, (left, right) = plt.subplots(1, 2, figsize=(11, 5.2))
for ax, column, title in ((left, "unserved_pct", "Demand left without power, % of the year's energy"),
                          (right, "total", "Cost of contract and exchange power, Rs crore a year")):
    ax.plot(sizes["booked_mw"], sizes[column], color=BLUE, linewidth=2.5)
    ax.axvline(mw, color=ORANGE, linewidth=1.5)
    ax.plot([0, mw], [none[column], chosen[column]], "o", color=ORANGE, markersize=9, markeredgecolor="white",
            markeredgewidth=2, linestyle="none", clip_on=False, zorder=5)
    ax.set_title(title, loc="left", fontsize=11, pad=12)
    ax.set_xlabel("Contract booked in advance, MW", color=MUTED)
    ax.set_xlim(0, 900)
    ax.set_ylim(0, None)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6")
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
right.set_ylim(0, 5000)
left.text(25, none["unserved_pct"] + 0.1, f"{none['unserved_pct']:.1f}% if nothing is booked", fontweight="bold")
left.text(mw - 12, 1.1, f"{chosen['unserved_pct']:.2f}% with\n{mw:,.0f} MW", ha="right", fontweight="bold")
right.text(25, none["total"] - 330, f"{none['total']:,.0f}", fontweight="bold")
right.text(mw - 12, chosen["total"] + 160, f"{chosen['total']:,.0f}", ha="right", fontweight="bold")
fig.suptitle(f"Booking {mw:,.0f} MW keeps the lights on, but costs {100 * (chosen['total'] / none['total'] - 1):.0f}% "
             "more than relying on the exchange", x=0.01, ha="left", fontsize=13, fontweight="bold")
fig.text(0.01, 0.01, "Example utility with Gujarat's demand pattern and a 1,000 MW peak, April 2024 to March 2025. "
         "Solar and wind come first; their cost is not included.", fontsize=9, color=MUTED)
fig.subplots_adjust(left=0.05, right=0.97, top=0.8, bottom=0.18, wspace=0.18)
fig.savefig(ROOT / "results/utility_booking.png", dpi=150)
