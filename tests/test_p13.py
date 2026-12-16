from types import SimpleNamespace

import numpy as np

from dudu.p13 import P13Rules, breakout_level, breakout_outcome


def test_breakout_uses_prior_closes_and_labels_following_five_sessions():
    close = np.full((30, 1), 10.)
    close[20:26, 0] = [12, 11, 11, 10, 11, 11]
    panel = SimpleNamespace(close=close, listed=close > 0, symbol_index={"A": 0})
    levels = breakout_level(panel)
    assert levels[20, 0] == 10
    assert breakout_outcome(panel, levels, 20, "A") == "failed_breakout"
    close[23, 0] = 11
    assert breakout_outcome(panel, levels, 20, "A") == "held_breakout"
    close[29, 0] = 20
    assert breakout_outcome(panel, levels, 29, "A") == "unavailable"


def test_early_exit_requires_two_closes_and_stays_pending():
    shape = (4, 1)
    close = np.array([[11.], [9.], [9.], [12.]])
    panel = SimpleNamespace(close=close, listed=close > 0)
    sig = SimpleNamespace(p=panel, idx={"A": 0}, ma=np.full(shape, 10.),
                          pool_size=np.full(4, 10), breadth=np.full(4, .6))
    strong = np.array([[True], [True], [False], [True]])
    rule = P13Rules(sig, [True]*4, strong, [True]*4, np.zeros(shape), exit_weakness=True)
    held = {"A": 100}
    assert rule.exits(1, held) == set()
    assert rule.exits(2, held) == {"A"}
    assert rule.exits(3, held) == {"A"}
    rule.clear("A")
    assert rule.exits(3, held) == set()
