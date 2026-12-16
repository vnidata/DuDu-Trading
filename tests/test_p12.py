import numpy as np
import pytest

from dudu.p12 import state_weights


def test_sparse_state_falls_back_to_equal():
    assert state_weights({"a": [1, 2], "b": [1, 1]}, [1, 2], start=0) == {"a": .5, "b": .5}


def test_ties_and_future_values():
    market = np.arange(1., 101.)
    nav = np.ones(105)
    nav[99:] = 2
    history = {"a": nav, "b": np.ones(105), "c": np.ones(105)}
    expected = {"a": .5, "b": .25, "c": .25}
    assert state_weights(history, market, start=0) == pytest.approx(expected)
    nav[100:] = .01
    assert state_weights(history, market, start=0) == pytest.approx(expected)


def test_return_assigned_to_state_before_session():
    market = np.arange(1., 101.)
    market[-1] = 1
    nav = np.ones(100)
    nav[-1] = 2
    history = {"a": nav, "b": np.ones(100)}
    assert state_weights(history, market, start=0, minimum=1) == {"a": .5, "b": .5}
    assert state_weights(history, market, conditional=False, start=0)["a"] > .5


def test_window_excludes_old_gains():
    nav = np.ones(200)
    nav[50:] = 2
    assert state_weights({"a": nav, "b": np.ones(200)}, np.arange(200.), start=0)["a"] == .5
