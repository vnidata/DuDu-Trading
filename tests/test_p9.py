from types import SimpleNamespace

import numpy as np

from dudu.p5 import retain
from dudu.p9 import P9Rules, rising_market


def signals():
    return SimpleNamespace(pool_size=[9, 10, 10, 10], breadth=[.1, .3, .29, .8],
                           idx={"A": 0}, p=SimpleNamespace(close=np.ones((4, 1))),
                           breadth_ok=lambda i, threshold, minimum: i == 3)


def test_rising_market_uses_completed_closes():
    prices = np.arange(65, dtype=float)
    before = rising_market(prices)
    assert not before[:59].any() and before[59]
    prices[60:] = 1
    after = rising_market(prices)
    assert np.array_equal(before[:60], after[:60])
    assert not after[60:].any()


def test_buy_requires_both_gates():
    rules = P9Rules(signals(), [True, True, True, False], buy=True)
    assert not rules.allow_buy(2, "A")
    assert not rules.allow_buy(3, "A")
    rules.rising[3] = True
    assert rules.allow_buy(3, "A")
    assert rules.blocked == 2


def test_defensive_exit_persists_until_filled():
    rules = P9Rules(signals(), [True]*4, sell=True)
    held = {"A": 100}
    assert not rules.exits(0, held)
    assert not rules.exits(1, held)
    assert rules.exits(2, held) == {"A"}
    assert rules.exits(3, held) == {"A"}
    rules.filled(3, "A", 100, -100, 500)
    assert not rules.exits(3, held)


def test_retention_uses_top_ten_and_keeps_five_slots():
    assert retain(list("ABCDEFGHIJK"), ["J", "K"], 10) == list("ABCDJ")
