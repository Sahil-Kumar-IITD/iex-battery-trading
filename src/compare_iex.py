"""Check our prices against the Excel files you exported from the IEX website.

Put the files in data/iex_downloads, then run:   python src/compare_iex.py
"""
import pandas as pd
from load_prices import ROOT, load_raw

COLUMNS = {"purchase bid": "buy_bid_mw", "sell bid": "sell_bid_mw",
           "mcv": "cleared_mw", "mcp": "price_rs_kwh"}


def read_export(path):
    """Find the price table in the sheet, wherever it starts, and tidy it."""
    sheet = pd.read_excel(path, header=None, dtype=object)
    text = sheet.astype(str).apply(lambda col: col.str.strip().str.lower())
    is_header = text.apply(lambda row: row.str.contains("time block").any()
                           and row.str.startswith("mcp").any(), axis=1)
    if not is_header.any():
        raise SystemExit(f"{path.name}: no 'Time Block' and 'MCP' headings. "
                         "Was the interval set to 15-Min-Block?")
    top = is_header.idxmax()
    where = {}
    for col, name in text.loc[top].items():
        for start, ours in {"date": "date", "time block": "time", **COLUMNS}.items():
            if name.startswith(start) and ours not in where:
                where[ours] = col
    body = sheet.loc[top + 1:, list(where.values())].copy()
    body.columns = list(where)
    body["date"] = body["date"].ffill()                   # the date is written once a day
    start = body["time"].astype(str).str.extract(r"^\s*(\d{2}:\d{2})\s*-")[0]
    body = body[start.notna()].assign(start_time=start)   # drops the summary rows
    body["date"] = body["date"].map(
        lambda d: pd.to_datetime(d, format="%d-%m-%Y") if isinstance(d, str) else pd.Timestamp(d))
    for col in COLUMNS.values():
        body[col] = pd.to_numeric(body[col].astype(str).str.replace(",", ""))
    body["price_rs_kwh"] /= 1000
    return body.drop(columns="time")


def main():
    files = sorted(f for f in (ROOT / "data/iex_downloads").glob("*.xls*")
                   if not f.name.startswith("~$"))
    if not files:
        raise SystemExit("No Excel files in data/iex_downloads yet.")
    ours = load_raw()
    for path in files:
        site = read_export(path)
        both = site.merge(ours, on=["date", "start_time"], how="left",
                          suffixes=("_site", "_ours"), indicator=True)
        print(f"\n{path.name}: {site['date'].min():%d %b %Y} to {site['date'].max():%d %b %Y}, "
              f"{site['date'].nunique()} days, {len(site)} blocks "
              f"(expected {site['date'].nunique() * 96})")
        missing = int((both["_merge"] == "left_only").sum())
        print("  blocks missing from our data:", missing)
        found = both[both["_merge"] == "both"]
        for col in COLUMNS.values():
            limit = 0.00001 if col == "price_rs_kwh" else 0.01
            gap = (found[f"{col}_site"] - found[f"{col}_ours"]).abs()
            print(f"  {col:13} {int((gap > limit).sum())} different, biggest gap {gap.max():.5f}")


if __name__ == "__main__":
    main()
