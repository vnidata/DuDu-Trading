from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from dudu.p2 import eligibility, replay, signal_book


def fixture(n=100):
    dates = pd.date_range("2022-01-01", periods=n)
    price = np.full((n, 1), 10000.)
    panel = SimpleNamespace(dates=dates, shape=price.shape, close=price, open=price.copy(),
                            high=price+100, low=price-100, volume=price*500,
                            symbols=["ABC"], symbol_index={"ABC":0}, listed=price>0)
    bank = SimpleNamespace(panel=panel, ceiling=price+700, floor=price-700,
                           atr_ref=lambda period: np.full_like(price, 200))
    episode = dict(ticker="ABC", first_trade_date="2022-01-01", last_trade_date=None, exchange="HOSE")
    return bank, episode


def test_date_boundary_and_listing_end():
    bank, ep = fixture()
    ep["last_trade_date"] = "2022-03-01"
    active, ready, adv = eligibility(bank.panel, [ep])
    assert not ready[18,0] and ready[19,0]
    assert active[59,0] and not active[60,0]
    assert adv[59,0] == 50e9
    with pytest.raises(ValueError):
        eligibility(bank.panel, [ep], [{"ticker":"ABC","start":"2022-01-03"}])
    bank.panel.dates = pd.date_range("2025-01-01", periods=100)
    with pytest.raises(PermissionError):
        eligibility(bank.panel, [ep])


def test_future_changes_leave_first_signal_intact():
    bank, ep = fixture()
    bm = pd.DataFrame({"close": np.full(100, 1000.)})
    def first():
        args = eligibility(bank.panel, [ep])
        return signal_book(bank, bm, *args)[59]
    before = first()
    assert before[1]["ActiveAdvisor"]
    bank.panel.close[60:] *= 1.5
    bm.loc[60:, "close"] = 1
    assert before == first()


def test_next_open_settlement_and_floor():
    bank, ep = fixture()
    active = eligibility(bank.panel, [ep])[0]
    row = dict(symbol="ABC", price=10000., adtv=50e9, score=.5, votes=3, atr=200.)
    def pick(rows):
        return {"cash_pct":.2}, {"a":rows}
    book = {59:pick([row]), 60:pick([]), 62:pick([]), 63:pick([])}
    bank.panel.open[63] = bank.floor[63]
    metrics, curve, orders = replay(bank, active, book, "a")
    assert [r[0] for r in orders] == [str(bank.panel.dates[i].date()) for i in (60,64)]
    assert orders[0][2] == 20000
    assert curve[-1] == pytest.approx(1e9 + sum(r[3] for r in orders))
    assert curve[-1] < 1e9 and metrics["open_positions"] == 0


def test_chandelier_trails_and_defers_exit():
    bank, ep = fixture()
    active = eligibility(bank.panel, [ep])[0]
    row = dict(symbol="ABC", price=10000., adtv=50e9, score=.5, votes=3, atr=200.)
    book = {59:({"cash_pct":.2}, {"a":[row]})}
    bank.panel.high[62] = 11000
    bank.panel.close[62] = 10600
    bank.panel.open[63] = bank.floor[63]
    fixed = replay(bank, active, book, "a", stop="fixed")[2]
    trail = replay(bank, active, book, "a", stop="trail")[2]
    assert len(fixed) == 1
    assert trail[-1][-1] == "stop" and trail[-1][0] == str(bank.panel.dates[64].date())
