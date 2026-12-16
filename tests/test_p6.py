from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from dudu.p5 import run
from dudu.p6 import Adaptive, bootstrap, change_ratio, combine


def test_rotation_counts_vacancies_and_excludes_lower_ranks():
    before={"X":list("ABCDEFG"),"Y":[]}
    assert change_ratio(before,{"X":list("BACDEHG"),"Y":[]})==0
    assert change_ratio(before,{"X":list("ABCFG"),"Y":[]})==.4
    assert change_ratio(before,{"X":[],"Y":[]})==1


def test_adaptive_spacing_risk_trigger_and_timeout():
    cb=Adaptive()
    ranks={i:{"X":["A"]} for i in range(40)}
    close=np.ones(60)
    assert cb(0,ranks,close,[100])
    assert not cb(2,ranks,close,[100,80])
    assert cb(3,ranks,close,[100,80])
    assert not cb(22,ranks,close,[100,80])
    assert cb(23,ranks,close,[100,80])
    assert cb.counts==dict(first=1,risk=1,timeout=1)


def test_independent_cash_is_value_weighted():
    a={"curve":[5e8,6e8],"cash":[1,.25]}
    b={"curve":[5e8,4e8],"cash":[1,.75]}
    nav,cash=combine([a,b])
    assert nav[-1]==1e9 and cash[-1]==pytest.approx(.45)
    with pytest.raises(ValueError):
        combine([a])


def test_bootstrap_constant_and_deterministic_decline():
    decreasing=np.power(.99,np.arange(80))
    curves={"a":[decreasing],"b":[np.ones(80)]}
    r=bootstrap(curves,block=5,paths=30,horizons=(40,))
    assert r["a"][40]["p25"]==1 and r["b"][40]["p25"]==0
    assert r["a"][40]["median_dd"]==pytest.approx(.99**40-1)
    assert r==bootstrap(curves,block=5,paths=30,horizons=(40,))


def test_three_close_confirmation_and_sleeve_cash():
    n=500
    px=np.full((n,1),10000.)
    p=SimpleNamespace(dates=pd.date_range("2020-01-01",periods=n),
                      symbol_index={"A":0},open=px,close=px,volume=px,listed=px>0)
    bank=SimpleNamespace(panel=p,floor=px*.93,ceiling=px*1.07)
    ranks={i:{"a":["A"]} for i in range(459,n)}
    def execute():
        return run(bank,p.listed,px*1e7,px[:,0],ranks,{"a":np.ones(n)},
                   initial=1e8,confirmation=3,offset=2)
    assert execute()["orders"][0][0]==str(p.dates[462].date())
    ranks[460]["a"]=[]
    r=execute()
    assert r["curve"][0]==1e8 and r["orders"][0][0]==str(p.dates[472].date())
    ranks[470]["a"]=[]
    assert execute()["orders"][0][0]==str(p.dates[482].date())
