from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from dudu.p5 import run
from dudu.p7 import Signals, Settings, TradingRules, positions, trade_stats


def market():
    price = np.full((500,1),10000.)
    panel = SimpleNamespace(dates=pd.date_range("2019-01-01",periods=len(price)),
                            symbol_index={"A":0},close=price,open=price.copy(),
                            volume=price.copy(),listed=price>0)
    bank=SimpleNamespace(panel=panel,floor=price*.93,ceiling=price*1.07,
                         atr_ref=lambda n:np.full_like(price,200.))
    adv=np.full_like(price,50e9)
    return bank,adv,Signals(bank,panel.listed,adv)


def execute(bank,adv,rules):
    return run(bank,bank.panel.listed,adv,np.ones(500),{i:{"test":["A"]} for i in range(459,499,10)},
               {"test":np.ones(500)},trade_rules=rules)


def test_fill_constraint_includes_slippage_and_does_not_move_entry_date():
    bank,adv,sig=market()
    bank.panel.open[460]=10100
    rules=TradingRules(sig,Settings(limit_gap=True))
    result=execute(bank,adv,rules)
    assert rules.blocked==1
    assert result["orders"][0][0]==str(bank.panel.dates[470].date())


def test_stop_waits_for_settlement_and_defers_locked_floor():
    bank,adv,sig=market()
    bank.panel.close[460]=9300
    bank.panel.open[463]=bank.floor[463]
    r=execute(bank,adv,TradingRules(sig,Settings(cut_losses=True)))
    assert r["orders"][1][-1]=="stop"
    assert r["orders"][1][0]==str(bank.panel.dates[464].date())
    records=positions(r["orders"],bank.panel,0)
    assert trade_stats(records)["total"]==pytest.approx(r["curve"][-1]-1e9)


def test_winner_does_not_override_liquidity_or_pending_sale():
    bank,adv,sig=market()
    rules=TradingRules(sig,Settings(keep_winners=True))
    rules.filled(458,"A",0,100,-900000.)
    bank.panel.close[459]=10100
    assert rules.select(459,["A"],[])==["A"]
    sig.liquid[459,0]=False
    assert rules.select(459,["A"],[])==[]
    sig.liquid[459,0]=True
    rules.pending.add("A")
    assert rules.select(459,["A"],[])==[]


def test_entry_filters_use_completed_history():
    bank,adv,sig=market()
    bank.panel.close[420:460]=np.arange(40).reshape(-1,1)*100+10000
    sig=Signals(bank,bank.panel.listed,adv)
    assert TradingRules(sig,Settings(trend=True)).allow_buy(459,"A")
    assert not TradingRules(sig,Settings(breadth=True)).allow_buy(459,"A")
    bank.panel.close[460:]=1
    revised=Signals(bank,bank.panel.listed,adv)
    assert TradingRules(revised,Settings(trend=True)).allow_buy(459,"A")
    assert not TradingRules(revised,Settings(chase_filter=True)).allow_buy(459,"A")


def test_round_trip_partial_fills_and_open_mark():
    bank,_,_=market()
    orders=[("1","A",200,-2000000,"buy"),("2","A",-100,1100000,"sell"),
            ("3","A",-100,1200000,"sell"),("4","A",100,-1010000,"buy")]
    stats=trade_stats(positions(orders,bank.panel,0))
    assert (stats["closed"],stats["open_positions"])==(1,1)
    assert stats["realized"]==300000 and stats["total"]==290000


def test_breadth_boundary_is_inclusive_and_fails_closed_on_short_history():
    prices=np.full((60,10),10000.)
    prices[49,:5]+=100
    p=SimpleNamespace(close=prices,listed=prices>0,symbol_index={"A":0})
    bank=SimpleNamespace(panel=p,atr_ref=lambda n:np.full_like(prices,200))
    eligible=p.listed.copy()
    adv=np.full_like(prices,40e9)
    sig=Signals(bank,eligible,adv)
    assert not sig.breadth_ok(48)
    assert sig.breadth_ok(49)
    assert not sig.breadth_ok(49,.55)
    prices[50:]*=2
    assert Signals(bank,eligible,adv).breadth[49]==.5
    adv[49,9]=0
    assert not Signals(bank,eligible,adv).breadth_ok(49)


def test_breadth_filter_never_prevents_a_rank_exit():
    bank,adv,sig=market()
    sig.pool_size[459]=10
    sig.breadth[459]=.5
    rules=TradingRules(sig,Settings(breadth=True))
    result=run(bank,bank.panel.listed,adv,np.ones(500),
               {i:{"test":["A"] if i==459 else []} for i in range(459,499,10)},
               {"test":np.ones(500)},trade_rules=rules)
    assert [r[-1] for r in result["orders"]]==["buy","sell"]


@pytest.mark.parametrize("pool,ratio,size_only,ratio_only,combined", [
    (0, 0, False, False, False),
    (9, 1, False, True, False),
    (10, .4, True, False, False),
    (10, .5, True, True, True),
])
def test_independent_entry_gates(pool, ratio, size_only, ratio_only, combined):
    _, _, sig = market()
    sig.pool_size[459] = pool
    sig.breadth[459] = ratio
    for cfg, expected in [
        (Settings(), True),
        (Settings(min_pool=10), size_only),
        (Settings(breadth=True, min_pool=1), ratio_only),
        (Settings(breadth=True), combined),
    ]:
        rules = TradingRules(sig, cfg)
        assert rules.allow_buy(459, "A") is expected
        assert rules.blocked == int(not expected)
