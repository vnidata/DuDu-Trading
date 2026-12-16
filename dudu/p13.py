"""P13 entry and exit rules for sideways markets."""
import numpy as np
import pandas as pd

from .p10 import P10Rules
from .p3 import market_state


def sideways_sessions(benchmark):
    return np.array([market_state(benchmark[max(0, i-49):i+1])[0] == "SIDEWAY"
                     for i in range(len(benchmark))])


def breakout_level(panel):
    """Highest close in the 20 completed sessions before the signal."""
    prices = pd.DataFrame(np.where(panel.listed, panel.close, np.nan))
    return prices.shift(1).rolling(20).max().to_numpy()


class P13Rules(P10Rules):
    def __init__(self, signals, rising, strong, sideways, level,
                 require_breakout=False, require_trend=False, exit_weakness=False):
        super().__init__(signals, rising, strong)
        self.sideways = sideways
        self.level = level
        self.require_breakout = require_breakout
        self.require_trend = require_trend
        self.exit_weakness = exit_weakness

    def allow_buy(self, i, symbol):
        if self.sideways[i]:
            j = self.sig.idx[symbol]
            close = self.sig.p.close[i, j]
            if ((self.require_breakout and not close > self.level[i, j])
                    or (self.require_trend and not close > self.sig.ma[i, j] > self.sig.slow[i, j])):
                self.blocked += 1
                return False
        return super().allow_buy(i, symbol)

    def exits(self, i, held):
        super().exits(i, held)
        if self.exit_weakness and i > 0 and self.sideways[i]:
            for symbol in held:
                j = self.sig.idx[symbol]
                if (not self.strong[i, j] and self.sig.p.listed[i-1:i+1, j].all()
                        and (self.sig.p.close[i-1:i+1, j] < self.sig.ma[i-1:i+1, j]).all()):
                    self.pending.add(symbol)
        return self.pending.intersection(held)


def breakout_outcome(panel, levels, signal, symbol):
    """Retrospective label for an entry. Never used to construct a signal."""
    j = panel.symbol_index[symbol]
    level = levels[signal, j]
    if not np.isfinite(level):
        return "unavailable"
    if panel.close[signal, j] <= level:
        return "no_breakout"
    future = slice(signal+1, signal+6)
    closes = panel.close[future, j]
    if len(closes) != 5 or not panel.listed[future, j].all() or not np.isfinite(closes).all():
        return "unavailable"
    return "failed_breakout" if (closes <= level).any() else "held_breakout"
