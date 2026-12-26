"""Step 1: load past IEX day-ahead prices, check them, save a clean file.

Run from the battery-trading folder:   python src/load_prices.py
Needs:                                 pip install -r requirements.txt
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/IEX_DAM_15min_ALL.csv"
CLEAN = ROOT / "data/clean/prices.csv"

# The regulator (CERC) limits the exchange price, and the limit has changed.
# Each row is: first delivery day it applies to, ceiling in Rs per kWh.
CEILINGS = [("2022-04-01", 20.0), ("2022-04-04", 12.0), ("2023-04-04", 10.0)]


def load_raw(path=RAW):
    raw = pd.read_csv(path)
    start = raw["TimeBlock"].str[:5]                      # "18:15 - 18:30" -> "18:15"
    out = pd.DataFrame({
        "date": pd.to_datetime(raw["Date"], format="%d-%m-%Y"),
        # Block 1 is 00:00-00:15 and block 96 is 23:45-24:00.
        "block": start.str[:2].astype(int) * 4 + start.str[3:].astype(int) // 15 + 1,
        "start_time": start,
        "buy_bid_mw": raw["PurchaseBid_MW"],
        "sell_bid_mw": raw["SellBid_MW"],
        "cleared_mw": raw["MCV_MW"],
        "price_rs_kwh": raw["MCP_Rs_MWh"] / 1000,         # 1 MWh = 1000 kWh
    })
    out["ceiling_rs_kwh"] = 0.0
    for first_day, ceiling in CEILINGS:
        out.loc[out["date"] >= first_day, "ceiling_rs_kwh"] = ceiling
    # The website rounds prices, so allow a gap of 0.001 Rs.
    out["at_ceiling"] = out["price_rs_kwh"] >= out["ceiling_rs_kwh"] - 0.001
    most_possible = out[["buy_bid_mw", "sell_bid_mw"]].min(axis=1)
    out["volume_odd"] = out["cleared_mw"] > most_possible + 0.1
    return out.sort_values(["date", "block"], ignore_index=True)


def check(p):
    """Each line is one question about the data. All of them should say OK."""
    days = pd.date_range(p["date"].min(), p["date"].max())
    blocks = p.groupby("date")["block"].agg(["count", "nunique"])
    tests = {
        "No calendar day is missing": len(days) == p["date"].nunique(),
        "Every day has 96 different blocks": bool((blocks == 96).all().all()),
        "No empty cells": not p.isna().any().any(),
        "No price is zero or negative": bool((p["price_rs_kwh"] > 0).all()),
        "No price is above the ceiling": bool(
            (p["price_rs_kwh"] <= p["ceiling_rs_kwh"] + 0.001).all()),
    }
    for question, ok in tests.items():
        print("OK  " if ok else "FAIL", question)
    # IEX's own site shows a few blocks where more power was sold than offered.
    # The prices look normal, so keep them, but mark them (volume_odd = True).
    print("NOTE", int(p["volume_odd"].sum()), "blocks have an odd volume, on",
          ", ".join(f"{d:%d %b %Y}" for d in p.loc[p["volume_odd"], "date"].unique()))
    return all(tests.values())


def summary(p):
    hour = (p["block"] - 1) // 4
    year = p["date"].dt.year
    return pd.DataFrame({
        "days": p.groupby(year)["date"].nunique(),
        "average": p.groupby(year)["price_rs_kwh"].mean(),
        "midday 11:00-14:00": p[hour.between(11, 13)].groupby(year)["price_rs_kwh"].mean(),
        "evening 18:00-23:00": p[hour.between(18, 22)].groupby(year)["price_rs_kwh"].mean(),
        "% of blocks at ceiling": p.groupby(year)["at_ceiling"].mean() * 100,
    }).round(2)


if __name__ == "__main__":
    prices = load_raw()
    print(f"{len(prices):,} rows, {prices['date'].min():%d %b %Y} to {prices['date'].max():%d %b %Y}")
    passed = check(prices)
    print("\nPrices in Rs per kWh\n" + summary(prices).to_string())
    if not passed:
        raise SystemExit("A check failed, so no clean file was saved.")
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    prices.to_csv(CLEAN, index=False)
    print("\nSaved", CLEAN.relative_to(ROOT))
