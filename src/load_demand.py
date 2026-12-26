"""Step 7a: make one year of hourly demand for an example utility in Gujarat.

It has Gujarat's real demand pattern (April 2024 to March 2025), scaled so the highest hour
is 1,000 MW. Solar and wind follow Gujarat's hourly weather pattern, and supply the same
share of power as they did for the state's utility.

Run:   python src/load_demand.py      (data/README.md says where to get the files)
"""
import pandas as pd
import costs
from load_prices import ROOT

RAW = ROOT / "data/raw/utility"
DEMAND = ROOT / "data/clean/utility_demand.csv"
PEAK_MW = 1_000

# Official figures for Gujarat, April 2024 to February 2025: million units, and highest MW.
# https://cea.nic.in/wp-content/uploads/power_supply/2025/02/PSP_Feb25_Provisional_Energy.pdf
# https://cea.nic.in/wp-content/uploads/power_supply/2025/02/PSP_Feb25_Provisional_Peak.pdf
CEA_ENERGY, CEA_PEAK = 138_514, 25_588


def build():
    load = pd.read_parquet(RAW / "load_state_hourly_fy2024_25.parquet")
    state = load[load["state_id"] == "IN-GJ"].set_index("timestamp")["p_set_mw"].sort_index()
    profiles = pd.read_parquet(RAW / "generator_profiles_weather2023.parquet")

    assert len(state) == 8760 and state.index.is_unique and state.gt(0).all()
    checked = state[:"2025-02-28 23:00"]
    print(f"Gujarat, Apr 2024 to Feb 2025: {checked.sum() / 1000:,.0f} million units, official {CEA_ENERGY:,}")
    print(f"Highest hour: {checked.max():,.0f} MW, official {CEA_PEAK:,}")
    assert abs(checked.sum() / 1000 / CEA_ENERGY - 1) < 0.03 and abs(checked.max() / CEA_PEAK - 1) < 0.03

    out = pd.DataFrame({"demand_mw": state / state.max() * PEAK_MW})
    for source, share in {"solar": costs.SOLAR_SHARE, "wind": costs.WIND_SHARE}.items():
        shape = profiles[profiles["profile_id"] == f"IN-GJ::{source}"].set_index("timestamp")["p_max_pu"]
        out[f"{source}_mw"] = shape * share * out["demand_mw"].sum() / shape.sum()
    assert out.notna().all().all()
    # What is left for coal contracts and the exchange to supply.
    out["needed_mw"] = (out["demand_mw"] - out["solar_mw"] - out["wind_mw"]).clip(lower=0)
    return out


if __name__ == "__main__":
    table = build()
    table.round(4).to_csv(DEMAND, index_label="hour_start")
    print(f"\nExample utility: highest demand {table['demand_mw'].max():,.0f} MW, average {table['demand_mw'].mean():,.0f} MW")
    print(f"Left after solar and wind: highest {table['needed_mw'].max():,.0f} MW, average {table['needed_mw'].mean():,.0f} MW")
