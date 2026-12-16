"""P10 close-based relative strength and post-stress recovery gates."""
import numpy as np
import pandas as pd

from .p9 import P9Rules


def strength(panel, benchmark):
    prices = pd.DataFrame(np.where(panel.listed, panel.close, np.nan))
    market = pd.Series(benchmark).pct_change(60, fill_method=None)
    return prices.pct_change(60, fill_method=None).gt(market, axis=0).to_numpy()


def recovery(signals, benchmark):
    close = pd.Series(benchmark)
    stress = pd.Series((signals.pool_size >= 10) & (signals.breadth < .30))
    recent = stress.shift(1, fill_value=False).rolling(20, min_periods=1).max().eq(1)
    return (recent & (close > close.rolling(20).mean()) &
            (signals.pool_size >= 10) & (signals.breadth >= .60)).to_numpy()


class P10Rules(P9Rules):
    def __init__(self, signals, rising, strong=None):
        super().__init__(signals, rising, buy=True, sell=True)
        self.strong = strong

    def allow_buy(self, i, s):
        if self.strong is not None and not self.strong[i, self.sig.idx[s]]:
            self.blocked += 1
            return False
        return super().allow_buy(i, s)
