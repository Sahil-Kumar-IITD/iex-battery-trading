"""Step 2: put the clean prices in a database and run every query in sql/.

Run load_prices.py first, then:   python src/build_database.py
SQLite is a database kept in one file. It comes with Python.
"""
import shutil
import sqlite3
import tempfile
from pathlib import Path

import pandas as pd
from load_prices import CEILINGS, CLEAN, ROOT

DB = ROOT / "data/clean/iex.db"


def build():
    prices = pd.read_csv(CLEAN)
    prices["hour"] = (prices["block"] - 1) // 4           # blocks 1-4 are hour 0 (00:00-01:00)
    for col in ("at_ceiling", "volume_odd"):
        prices[col] = prices[col].astype(int)             # SQLite stores True/False as 1/0
    # Build in a temporary folder first: databases can fail on shared drives.
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder) / "iex.db"
        con = sqlite3.connect(temp)
        # The primary key stops the same block from being stored twice.
        con.execute("""CREATE TABLE prices (
            date TEXT, block INTEGER, start_time TEXT, hour INTEGER,
            buy_bid_mw REAL, sell_bid_mw REAL, cleared_mw REAL, price_rs_kwh REAL,
            ceiling_rs_kwh REAL, at_ceiling INTEGER, volume_odd INTEGER,
            PRIMARY KEY (date, block))""")
        prices.to_sql("prices", con, if_exists="append", index=False)
        con.execute("CREATE TABLE ceilings (valid_from TEXT PRIMARY KEY, ceiling_rs_kwh REAL)")
        con.executemany("INSERT INTO ceilings VALUES (?, ?)", CEILINGS)
        con.commit()
        print(con.execute("SELECT COUNT(*) FROM prices").fetchone()[0], "rows stored")
        for query in sorted((ROOT / "sql").glob("*.sql")):
            result = pd.read_sql(query.read_text(encoding="utf-8"), con)
            print(f"\n{query.stem}\n{result.to_string(index=False)}")
        con.close()
        shutil.copyfile(temp, DB)
    print("\nSaved", DB.relative_to(ROOT))


if __name__ == "__main__":
    build()
