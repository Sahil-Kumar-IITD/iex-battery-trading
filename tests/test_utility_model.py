"""Checks on made-up numbers, so no outside data is needed.   Run: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from utility_model import Case, choose, replay  # noqa: E402


def made_up_year(seed, blocks=400):
    rng = np.random.default_rng(seed)
    need = rng.uniform(300, 900, blocks)
    full = rng.random(blocks) < 0.8
    return pd.DataFrame({"needed_mw": need, "demand_mw": need * 1.1,
                         "price_rs_kwh": np.where(full, rng.uniform(1, 9, blocks), 10.0),
                         "exchange_cost": np.where(full, rng.uniform(1.5, 9.5, blocks), 10.9),
                         "fill": np.where(full, 1.0, rng.uniform(0.1, 0.6, blocks))})


@pytest.mark.parametrize("seed", range(4))
def test_solver_matches_trying_every_size(seed):
    year = made_up_year(seed)
    case = Case(unserved_limit=0.01)
    booked = choose(year, case)
    rows = [replay(year, mw, case) for mw in np.arange(0, 901, 1.0)]
    best = min((r for r in rows if r["unserved_pct"] <= 1.0), key=lambda r: r["total"])
    assert abs(booked - best["booked_mw"]) <= 1


def test_one_block_by_hand():
    # Need 100 MW, 60 booked. The other 40 are bid for, and 25% of that is filled: 10 bought, 30 short.
    year = pd.DataFrame({"needed_mw": [100.0], "demand_mw": [100.0], "price_rs_kwh": [10.0],
                         "exchange_cost": [11.0], "fill": [0.25]})
    row = replay(year, 60, Case(fixed=4, fuel=2))
    rupees = (60 * 4 + 60 * 2 + 10 * 11) * 250          # one block of 1 MW is 250 kWh
    assert row["total"] * 1e7 == pytest.approx(rupees)
    assert row["unserved_pct"] == pytest.approx(30)


def test_book_nothing_if_the_exchange_is_cheap_and_always_delivers():
    year = made_up_year(1).assign(fill=1.0, exchange_cost=3.0)
    assert choose(year) == pytest.approx(0, abs=1e-6)


def test_no_shortage_when_the_highest_need_is_booked():
    year = made_up_year(2)
    assert replay(year, year["needed_mw"].max())["unserved_pct"] == 0
