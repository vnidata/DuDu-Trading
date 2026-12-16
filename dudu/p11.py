"""P11 overlays on QC. All decisions use the completed signal session."""
from collections import Counter

from .p10 import P10Rules


class P11Rules(P10Rules):
    def __init__(self, signals, rising, strong, scale=False, extend=False, consensus=False, redistribute=False):
        super().__init__(signals, rising, strong)
        self.scale = scale
        self.extend = extend
        self.consensus = consensus
        self.redistribute = redistribute

    def winner(self, i, s):
        j = self.sig.idx[s]
        return (s in self.cost and s not in self.pending and self.sig.liquid[i, j]
                and self.strong[i, j] and self.sig.p.close[i, j] > self.cost[s]
                and self.sig.p.close[i, j] > self.sig.ma[i, j] > self.sig.slow[i, j])

    def select(self, i, previous, picks):
        if not self.extend:
            return picks
        keep = [s for s in previous if self.winner(i, s)]
        self.retained += len(set(keep) - set(picks))
        return (keep + [s for s in picks if s not in keep])[:5]

    def allocate(self, i, targets, budget, ranks):
        if not targets or not (self.scale or self.consensus):
            return targets
        votes = Counter(s for names in ranks.values() for s in names[:5])
        adjusted = {}
        for s, weight in targets.items():
            factor = 1.5 if self.scale and self.winner(i, s) else 1.
            if self.consensus and votes[s] >= 2:
                factor *= 1.5
            adjusted[s] = weight * factor
        if self.redistribute:
            budget = min(budget, sum(targets.values()))
        total = sum(adjusted.values())
        if total > budget:
            return {s: weight * budget / total for s, weight in adjusted.items()}
        return adjusted
