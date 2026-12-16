"""Rank individual QC portfolios on realized returns grouped by prior market state."""
import numpy as np

from .p3 import advisor_weights, market_state


def state_weights(history, benchmark, conditional=True, start=459, window=126, minimum=30):
    """Each daily return belongs to the state known before that session."""
    i = len(benchmark) - 1
    first = max(start + 1, i - window + 1)
    days = np.arange(first, i + 1)
    if conditional:
        current = market_state(benchmark)[0]
        days = np.array([t for t in days if market_state(benchmark[:t])[0] == current], dtype=int)
    if len(days) < minimum:
        return advisor_weights(history, False)
    scores = []
    for nav in history.values():
        values = np.asarray(nav[first-1:i+1])
        scores.append(np.log(values[1:] / values[:-1])[days-first].sum())
    scores = np.asarray(scores)
    ranks = np.array([1 + (scores < s).sum() + ((scores == s).sum()-1)/2 for s in scores])
    return dict(zip(history, ranks / ranks.sum()))
