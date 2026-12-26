"""Checks on made-up prices, so no IEX data is needed.   Run: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from battery_model import Battery, money, plan_day  # noqa: E402

random_days = [np.random.default_rng(seed).uniform(1, 10, 96) for seed in range(5)]


@pytest.mark.parametrize("prices", random_days)
def test_plan_respects_the_battery_limits(prices):
    battery = Battery()
    plan = plan_day(prices, battery)
    assert plan[["buy_mw", "sell_mw"]].to_numpy().max() <= battery.power_mw + 1e-6
    assert plan["stored_mwh"].between(-1e-6, battery.energy_mwh + 1e-6).all()
    assert plan["sell_mw"].sum() * 0.25 <= battery.energy_mwh + 1e-6
    assert not ((plan["buy_mw"] > 1e-6) & (plan["sell_mw"] > 1e-6)).any()


@pytest.mark.parametrize("prices", random_days)
def test_energy_adds_up(prices):
    plan = plan_day(prices)
    left = (0.85 * plan["buy_mw"] - plan["sell_mw"]).cumsum() * 0.25
    assert np.allclose(left, plan["stored_mwh"], atol=1e-4)


def test_matches_an_answer_worked_out_by_hand():
    # Rs 2 until 4 pm, then Rs 10. Buy 2 / 0.85 MWh at Rs 2 and sell 2 MWh at Rs 10.
    prices = np.where(np.arange(96) < 64, 2.0, 10.0)
    spent, earned = money(plan_day(prices))
    assert spent == pytest.approx(2 / 0.85 * 1000 * 2, abs=1)
    assert earned == pytest.approx(2 * 1000 * 10, abs=1)


def test_does_nothing_when_the_gap_is_too_small():
    # Buying at 5 costs 5 / 0.85 = 5.88 per unit sold, so selling at 5.5 loses money.
    prices = np.where(np.arange(96) < 48, 5.0, 5.5)
    plan = plan_day(prices)
    assert plan["buy_mw"].sum() == pytest.approx(0)


def test_costs_stop_a_trade_that_no_longer_pays():
    prices = np.where(np.arange(96) < 48, 5.0, 7.0)
    assert plan_day(prices)["sell_mw"].sum() > 0
    assert plan_day(prices, cost_per_kwh_sold=2.0)["sell_mw"].sum() == pytest.approx(0)
