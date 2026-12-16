from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest

from dudu.p4 import attribution, cushion_limit, episodes, stress


def test_recovered_and_open_episodes():
    nav=[100,100,80,90,100,110,88,99]
    done, live = episodes(nav, list(range(8)))
    assert done["peak"]==1 and done["recovery"]==4 and done["sessions"]==3
    assert live["recovery"] is None and live["required_gain"]==pytest.approx(110/99-1)
    assert episodes([100,101], [0,1]) == []


def test_cushion_limit():
    assert cushion_limit([100]) == .5
    assert cushion_limit([100,80]) == .125
    assert cushion_limit([100,74]) == 0
    assert cushion_limit([100,120]) == .5


def test_stress_does_not_apply_to_cash_or_reset_peak():
    r=stress([100,90],[1,.5],["a","b"],3)
    assert r["depth"] == pytest.approx(.9*(.5+.5*.93**3)-1)
    assert r["date"]=="b"
    assert stress([100],[1],["x"],5)["depth"]==0


def test_accounting_with_carried_inventory_and_execution_costs():
    dates=pd.date_range("2017-01-01", "2024-12-31")
    n=len(dates)
    px=np.full((n,1),10000.)
    px[1575:]=10500.
    panel=SimpleNamespace(dates=dates,shape=px.shape,open=px,close=px,symbol_index={"X":0})
    nav=np.full(n,1e9)
    nav[1000:]-=1000
    nav[1575:]+=50000
    nav[1600:]-=1500
    r=dict(curve=nav,orders=[(str(dates[1000].date()),"X",100,-1001000,"buy"),
                             (str(dates[1600].date()),"X",-100,1048500,"sell")])
    table=attribution(panel,r,{"X":"A"},459)
    assert table["full"]["cost"] == 2500
    assert table["full"]["net"] == 47500
    assert table["late"]["net"] == 48500
    assert table["late"]["sectors"][0]["gross"] == 50000
    nav[-1] += 1
    with pytest.raises(ValueError):
        attribution(panel,r,{"X":"A"},459)
