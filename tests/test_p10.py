from types import SimpleNamespace

import numpy as np

from dudu.p10 import P10Rules, recovery, strength


def test_recovery_requires_recent_stress_and_expires():
    sig = SimpleNamespace(pool_size=np.full(50, 10), breadth=np.full(50, .60))
    sig.breadth[21] = .29
    sig.breadth[23] = .59
    close = np.arange(50.)
    flag = recovery(sig, close)
    assert not flag[:22].any()
    assert flag[22] and not flag[23] and flag[41] and not flag[42]
    sig.pool_size[21] = 9
    assert not recovery(sig, close).any()


def test_relative_strength_needs_history_and_is_causal():
    price = np.ones((65, 3))
    price[60] = [2, 1, 3]
    p = SimpleNamespace(close=price, listed=price > 0)
    p.listed[0, 2] = False
    market = np.ones(65)
    result = strength(p, market)
    assert not result[:60].any()
    assert result[60].tolist() == [True, False, False]
    price[61:] = 100
    assert np.array_equal(result[:61], strength(p, market)[:61])


def test_quality_filter_preserves_market_gate_and_exit():
    sig = SimpleNamespace(idx={"X": 0}, pool_size=[10]*3, breadth=[.7, .7, .2])
    rules = P10Rules(sig, [True, False, False], np.array([[False], [True], [True]]))
    assert not rules.allow_buy(0, "X")
    assert not rules.allow_buy(1, "X")
    assert rules.blocked == 2
    assert rules.exits(2, {"X": 100}) == {"X"}
