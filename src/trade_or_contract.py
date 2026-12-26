"""Step 5: subtract real costs, then compare trading with a fixed yearly contract.

Run:   python src/trade_or_contract.py      (about a minute)
All results are in Rs lakh per MW per year, for a 2-hour battery. 1 lakh = 1,00,000.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace

import pandas as pd
import costs
from battery_model import Battery, plan_day
from load_prices import CLEAN, ROOT

LAKH = 100_000
BLOCK_KWH = 250              # 1 MW for one block


@dataclass
class Case:
    """One set of assumptions. The defaults are the main case."""
    hours: float = 2.0           # how long it can sell at full power
    cycles: float = 1.0
    efficiency: float = costs.EFFICIENCY
    network_charge: float = costs.NETWORK_CHARGE
    wear: float = costs.WEAR
    gap_shrinks: float = 0.0     # 0.2 = every price moves 20% closer to that day's average


def one_day(job):
    past, real, case = job
    if case.gap_shrinks:
        past, real = (p.mean() + (1 - case.gap_shrinks) * (p - p.mean()) for p in (past, real))
    # Power lost on the network has to be bought too, so it works like lower efficiency.
    battery = Battery(energy_mwh=case.hours, efficiency=case.efficiency * (1 - costs.NETWORK_LOSS),
                      max_cycles=case.cycles)
    fees = costs.EXCHANGE_FEE + costs.GRID_OPERATOR_FEE
    plan = plan_day(past, battery, cost_per_kwh_sold=fees + case.wear,
                    cost_per_kwh_bought=fees + case.network_charge)
    bought = plan["buy_mw"].to_numpy() * BLOCK_KWH
    sold = plan["sell_mw"].to_numpy() * BLOCK_KWH
    return {"earned": (sold * real).sum(), "power_bought": (bought * real).sum(),
            "fees": (bought.sum() + sold.sum()) * fees,
            "network_charge": bought.sum() * case.network_charge,
            "wear": sold.sum() * case.wear, "rounds": sold.sum() / (case.hours * 1000)}


def trade(case, table, pool, last_days=None):
    """Average result per year, planning each day from the 7 days before it."""
    first = len(table) - last_days if last_days else 7
    jobs = [(table.iloc[i - 7:i].mean().to_numpy(), table.iloc[i].to_numpy(), case)
            for i in range(first, len(table))]
    days = pd.DataFrame(list(pool.map(one_day, jobs, chunksize=20)), index=table.index[first:])
    days["net"] = (days["earned"] - days["power_bought"] - days["fees"]
                   - days["network_charge"] - days["wear"])
    return days


def contract(rounds_used=costs.CONTRACT_CYCLES, wear=costs.WEAR, with_grant=True):
    """The buyer supplies the charging power, so the owner pays only for wear."""
    r, n = costs.DISCOUNT_RATE, costs.CONTRACT_YEARS
    grant = 2 * costs.GRANT_PER_MWH * r / (1 - (1 + r) ** -n) if with_grant else 0
    payment = costs.CONTRACT_RS_PER_MW_MONTH * 12
    worn = rounds_used * 2000 * 365 * wear
    return {"payment": payment / LAKH, "grant": grant / LAKH, "wear": worn / LAKH,
            "net": (payment + grant - worn) / LAKH}


def main():
    table = pd.read_csv(CLEAN).pivot(index="date", columns="block", values="price_rs_kwh")
    with ProcessPoolExecutor() as pool:
        # Full 12-month periods ending on 6 November, so that every period has every season.
        ends = ["2023-11-06", "2024-11-06", "2025-11-06", "2026-11-06"]
        yearly = []
        for name, cycles in (("one round a day", 1.0), ("up to two rounds a day", 2.0)):
            days = trade(Case(cycles=cycles), table, pool)
            for end in ends:
                start = f"{int(end[:4]) - 1}-11-07"
                part = days.loc[start:end]
                row = part.mean() * 365 / LAKH
                row["rounds"] = part["rounds"].mean()
                yearly.append({"plan": name, "12 months to": end, "days": len(part), **row})
        # "days" now holds the two-round plan. How uneven is the income by month?
        months = days.loc["2022-11-07":"2026-11-06"].groupby(lambda d: d[:7])["net"].agg(["mean", "size"])
        months = months.loc[months["size"] >= 28, "mean"] * 365 / 12 / LAKH
        yearly = pd.DataFrame(yearly).round(2)
        print("TRADING, Rs lakh per MW per year (rounds = average per day)")
        print(yearly.to_string(index=False))
        print(f"Monthly trading income after costs: lowest {months.min():.2f} lakh ({months.idxmin()}), "
              f"highest {months.max():.2f} lakh ({months.idxmax()})")
        yearly.to_csv(ROOT / "results/trading_after_costs.csv", index=False)

        print("\nCONTRACT, Rs lakh per MW per year")
        for label, c in {"buyer uses two rounds a day": contract(),
                         "buyer uses one round a day": contract(rounds_used=1),
                         "two rounds, no grant": contract(with_grant=False)}.items():
            print(f"  {label:30}", {k: round(v, 2) for k, v in c.items()})

        print("\nWHAT IF? Last 12 months, up to two rounds a day")
        base = Case(cycles=2.0)
        what_if = {"main case": base,
                   "no network charge": replace(base, network_charge=0.0),
                   "extra Rs 1/kWh of state charges": replace(base, network_charge=base.network_charge + 1),
                   "efficiency 80%": replace(base, efficiency=0.80),
                   "efficiency 90%": replace(base, efficiency=0.90),
                   "battery lasts 4,000 rounds": replace(base, wear=costs.WEAR * 1.5),
                   "battery lasts 10,000 rounds": replace(base, wear=costs.WEAR * 0.6),
                   **{f"daily price gap {s}% smaller": replace(base, gap_shrinks=s / 100)
                      for s in (10, 20, 30, 40, 50)},
                   "20% smaller gap and Rs 1 extra": replace(
                       base, gap_shrinks=0.2, network_charge=base.network_charge + 1)}
        rows = []
        for label, case in what_if.items():
            days = trade(case, table, pool, last_days=365)
            deal = contract(wear=case.wear)["net"]
            net = days["net"].mean() * 365 / LAKH
            rows.append({"what if": label, "trading": net, "contract": deal,
                         "trading minus contract": net - deal, "rounds": days["rounds"].mean()})
        rows = pd.DataFrame(rows).round(2)
        print(rows.to_string(index=False))
        rows.to_csv(ROOT / "results/what_if.csv", index=False)


if __name__ == "__main__":
    print(f"Battery wear: Rs {costs.WEAR:.2f} per kWh sold. "
          f"Network charge: Rs {costs.NETWORK_CHARGE:.2f} per kWh bought.\n")
    main()
