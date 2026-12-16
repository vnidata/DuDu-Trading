"""P9 entry and defensive exit overlays for the P8 W baseline."""
import pandas as pd

from .p7 import Settings, TradingRules


def rising_market(benchmark):
    """Require a close above a rising 50-session average."""
    close = pd.Series(benchmark)
    mean = close.rolling(50).mean()
    return ((close > mean) & (mean > mean.shift(10))).to_numpy()


class P9Rules(TradingRules):
    def __init__(self, signals, rising, buy=False, sell=False):
        super().__init__(signals, Settings(breadth=True))
        self.rising = rising
        self.buy = buy
        self.sell = sell

    def allow_buy(self, i, s):
        if self.buy and not self.rising[i]:
            self.blocked += 1
            return False
        return super().allow_buy(i, s)

    def exits(self, i, held):
        # Keep a triggered exit pending through settlement and locked floors.
        if self.sell and self.sig.pool_size[i] >= 10 and self.sig.breadth[i] < .30:
            self.pending.update(held)
        return self.pending.intersection(held)
