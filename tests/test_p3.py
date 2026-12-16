import numpy as np
import pytest

from dudu.p3 import (Policy, advisor_weights, exposure, market_state,
                     security_weights, simulate)
from tests.test_p2 import fixture


def test_market_states():
    assert market_state(np.arange(50)) == ("BULL",.95)
    assert market_state(np.arange(50)[::-1]) == ("BEAR",.30)
    assert market_state(np.ones(50)) == ("SIDEWAY",.70)
    assert market_state(np.ones(49)) == ("NEUTRAL",.80)


def test_rank_weights_only_after_full_window():
    hist = {str(i):[100.]*126 for i in range(7)}
    assert set(advisor_weights(hist,True).values()) == {1/7}
    hist["6"][-1] = 150
    assert set(advisor_weights(hist,True).values()) == {1/7}
    for h in hist.values():
        h.append(h[-1])
    w = advisor_weights(hist,True)
    assert w["6"] == .25 and sum(w.values()) == pytest.approx(1)
    assert w["1"] == w["0"]


def test_drawdown_thresholds_and_volatility():
    flat = np.full(50,100.)
    guard = Policy(protect=True)
    assert exposure(guard,flat,[100.,90.])[1] == pytest.approx(.35)
    assert exposure(guard,flat,[100.,85.])[1] == pytest.approx(.175)
    assert exposure(guard,flat,[100.]+[80.]*63)[1] == pytest.approx(.7)
    prices = np.tile([50.,100.],25)
    assert exposure(Policy(volatility=True),prices,[100.])[1] < .3


def test_shared_security_is_capped_and_unfilled_budget_stays_cash():
    picks = dict(a=[{"symbol":"AAA"}],b=[{"symbol":"AAA"}],c=[])
    weights = security_weights(picks,dict(a=.3,b=.3,c=.4),.95)
    assert weights == {"AAA":.2}


def test_no_future_leak_and_no_early_positions():
    bank,_ = fixture(200)
    active = np.ones(bank.panel.shape,dtype=bool)
    benchmark = np.full(200,100.)
    signals = {i:({"regime":"SIDEWAY"},{"x":[dict(symbol="ABC",price=10000,adtv=1e11)],"y":[]})
               for i in (49,179,189)}
    history = {"x":[100.]*200,"y":[100.]*200}
    def run():
        return simulate(bank,active,benchmark,signals,history,Policy("momentum",volatility=True),start=49)
    before = run()
    assert before["orders"][0][0] == str(bank.panel.dates[50].date())
    history["y"][180] = 1e6
    bank.panel.close[180:] *= 1.1
    assert before["decisions"][:2] == run()["decisions"][:2]
    benchmark[0] = np.nan
    with pytest.raises(ValueError):
        run()
