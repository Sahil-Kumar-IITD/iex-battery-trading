"""Step 8a: yearly trading cash for the finance sheet, if the daily price gap shrinks.

The finance sheet pays for the battery itself, so battery wear is not taken off here.
(It still guides which trades the model makes.)

Run:   python src/trading_income.py      (under a minute)
"""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from load_prices import CLEAN, ROOT
from trade_or_contract import LAKH, Case, trade

if __name__ == "__main__":
    table = pd.read_csv(CLEAN).pivot(index="date", columns="block", values="price_rs_kwh")
    rows = []
    with ProcessPoolExecutor() as pool:
        for shrink in (0, 10, 20, 30, 40, 50):
            days = trade(Case(cycles=2.0, gap_shrinks=shrink / 100), table, pool, last_days=365)
            rows.append({"gap_shrinks_pct": shrink,
                         "cash_lakh_per_mw": (days["net"] + days["wear"]).sum() / LAKH,
                         "rounds_a_year": days["rounds"].sum()})
    rows = pd.DataFrame(rows).round(2)
    print("Last 12 months, up to two rounds a day, Rs lakh per MW per year\n" + rows.to_string(index=False))
    rows.to_csv(ROOT / "results/trading_income.csv", index=False)
