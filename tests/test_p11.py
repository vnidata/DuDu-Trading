from types import SimpleNamespace

import numpy as np
import pytest

from dudu.p11 import P11Rules


def rules(**flags):
    sig = SimpleNamespace(idx={"A": 0, "B": 1}, liquid=np.array([[True, True]]),
                          p=SimpleNamespace(close=np.array([[12., 12.]])),
                          ma=np.array([[11., 11.]]), slow=np.array([[10., 10.]]))
    r = P11Rules(sig, [True], np.array([[True, True]]), **flags)
    r.cost = {"A": 10., "B": 13.}
    return r


def test_scale_only_profitable_and_trending_positions():
    r = rules(scale=True)
    assert r.allocate(0, {"A": .1, "B": .1}, .5, {}) == pytest.approx({"A": .15, "B": .1})
    r.sig.ma[0, 0] = 9
    assert r.allocate(0, {"A": .1}, .5, {}) == {"A": .1}


def test_extension_respects_pending_sales_liquidity_and_slots():
    r = rules(extend=True)
    picks = list("CDEFG")
    assert r.select(0, ["A", "B"], picks) == list("ACDEF")
    r.pending.add("A")
    assert r.select(0, ["A"], picks) == picks
    r.pending.clear()
    r.sig.liquid[0, 0] = False
    assert r.select(0, ["A"], picks) == picks


def test_consensus_counts_top_five_and_preserves_budget():
    r = rules(consensus=True)
    ranks = {"one": ["A", "B"], "two": list("ACDEFB")}
    targets = {"A": .1, "B": .1}
    assert r.allocate(0, targets, .2, ranks) == pytest.approx({"A": .12, "B": .08})
    assert r.allocate(0, targets, 0., ranks) == {"A": 0., "B": 0.}
    assert targets == {"A": .1, "B": .1}


def test_normalized_consensus_does_not_spend_unused_budget():
    r = rules(consensus=True, redistribute=True)
    targets = {"A": .1, "B": .1}
    ranks = {"one": ["A", "B"], "two": ["A"]}
    assert r.allocate(0, targets, .8, ranks) == pytest.approx({"A": .12, "B": .08})
