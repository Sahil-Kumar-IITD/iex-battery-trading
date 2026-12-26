"""Step 7: work out the numbers the web page needs, and put them inside docs/index.html.

The page gets only results and one 7-day average. It never gets IEX's price files.
Run:   python src/build_page_data.py        (about 3 minutes)
"""
import json
import re
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
import costs
from load_prices import CLEAN, ROOT
from trade_or_contract import LAKH, Case, one_day

PAGE = ROOT / "docs/index.html"
HOURS, EFFICIENCIES, ROUNDS = (1, 2, 4), (80, 85, 90), (1, 2)
SMALLER_GAPS = (0, 10, 20, 30, 40, 50)
ENDS = ("2023-11-06", "2024-11-06", "2025-11-06", "2026-11-06")


def net_per_year(days):
    net = sum(d["earned"] - d["power_bought"] - d["fees"] - d["network_charge"] - d["wear"]
              for d in days)
    return round(net / len(days) * 365 / LAKH, 2)


def main():
    table = pd.read_csv(CLEAN).pivot(index="date", columns="block", values="price_rs_kwh")
    first = table.index.get_loc("2022-11-07")
    last_year = table.index.get_loc("2025-11-07")
    past = {i: table.iloc[i - 7:i].mean().to_numpy() for i in range(first, len(table))}
    real = {i: table.iloc[i].to_numpy() for i in past}

    results = {}
    with ProcessPoolExecutor() as pool:
        for hours in HOURS:
            for efficiency in EFFICIENCIES:
                for rounds in ROUNDS:
                    def run(smaller, start):
                        case = Case(cycles=rounds, efficiency=efficiency / 100,
                                    gap_shrinks=smaller / 100, hours=hours)
                        jobs = [(past[i], real[i], case) for i in range(start, len(table))]
                        return list(pool.map(one_day, jobs, chunksize=30))

                    every_day = run(0, first)
                    dates = list(table.index[first:])
                    years = [net_per_year([d for day, d in zip(dates, every_day)
                                           if f"{int(end[:4]) - 1}-11-07" <= day <= end])
                             for end in ENDS]
                    gaps = [years[-1]] + [net_per_year(run(s, last_year)) for s in SMALLER_GAPS[1:]]
                    results[f"{hours}-{efficiency}-{rounds}"] = {"years": years, "gaps": gaps}
                    print(hours, efficiency, rounds, results[f"{hours}-{efficiency}-{rounds}"], flush=True)

    data = {
        "example": {"planFor": "2026-11-07", "from": table.index[-7], "to": table.index[-1],
                    "average": [round(x, 3) for x in table.iloc[-7:].mean()]},
        "past": results,
        "costs": {"feeEachWay": costs.EXCHANGE_FEE + costs.GRID_OPERATOR_FEE,
                  "networkCharge": round(costs.NETWORK_CHARGE, 5), "networkLoss": costs.NETWORK_LOSS,
                  "wear": round(costs.WEAR, 4), "discountRate": costs.DISCOUNT_RATE,
                  "contractYears": costs.CONTRACT_YEARS},
    }
    page = PAGE.read_text(encoding="utf-8")
    page, found = re.subn(r"(/\* DATA START \*/).*?(/\* DATA END \*/)",
                          lambda m: f"{m[1]} const DATA = {json.dumps(data)}; {m[2]}", page, flags=re.S)
    if found != 1:
        raise SystemExit("Could not find the DATA markers in docs/index.html")
    PAGE.write_text(page, encoding="utf-8")
    print("Updated", PAGE.relative_to(ROOT))


if __name__ == "__main__":
    main()
