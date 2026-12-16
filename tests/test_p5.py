from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest

from dudu.p5 import affordable, filtered, retain, run, slip


def test_rank_retention_drops_below_band_and_keeps_only_five():
    ranked = list("ABCDEFGHIJ")
    assert retain(ranked,list("AFGHI"),5) == list("ABCDE")
    assert retain(ranked,list("AFGHI"),8) == list("ABFGH")
    assert retain(["C"],["Z"],8)==["C"]
    assert retain([],["A"],8)==[]


def test_band_does_not_block_exits_or_mandatory_risk_cuts():
    prices = dict(A=10,B=10,C=10)
    held = dict(A=1000,B=400,C=100)
    target = dict(A=900,B=500)
    assert filtered(target,held,prices,200000,.01,.5)==dict(A=1000,B=400)
    assert filtered(target,held,prices,200000,.01,.065)==dict(A=900,B=400)
    assert filtered(dict(A=0),held,prices,200000,.01,.1)==dict(A=0)
    assert filtered(target,held,prices,100000,.01,.5)==target


def test_impact_monotonic_and_cost_budget():
    assert slip(1e8,1e10,"impact")==pytest.approx(.0015)
    assert slip(1e8,1e10,"impact") > slip(1e8,1e11,"impact")
    assert slip(1e8,1e10,"adverse")==pytest.approx(.003)
    assert slip(1e8,0,"impact")==.01
    assert slip(1e8,np.nan,"impact")==.01
    assert slip(1e8,1e10,"fixed")==.001
    assert affordable(200,10000.,2e6,1e10,"impact",.0015)==100


def test_signal_only_uses_prior_liquidity_and_offset_is_effective():
    n=500
    prices=np.full((n,1),10000.)
    panel=SimpleNamespace(dates=pd.date_range("2019-01-01",periods=n),symbol_index={"A":0},
                          close=prices,open=prices,volume=prices,listed=prices>0)
    bank=SimpleNamespace(panel=panel,ceiling=prices*1.07,floor=prices*.93)
    adv=np.full_like(prices,40e9)
    def check():
        return run(bank,prices>0,adv,prices[:,0],
                   {i:{"test":["A"]} for i in range(464,n-1,10)},
                   {"test":np.ones(n)},offset=5,mode="impact")
    before=check()
    assert before["orders"][0][0]==str(panel.dates[465].date())
    adv[465:]=1e7
    assert before["orders"][0]==check()["orders"][0]
    panel.dates=pd.date_range("2025-01-01",periods=n)
    with pytest.raises(PermissionError):
        check()
