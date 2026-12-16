"""Optional trading rules for the P6 split accounts, using completed closes only."""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Settings:
    chase_filter: bool = False
    keep_winners: bool = False
    cut_losses: bool = False
    trend: bool = False
    breadth: bool = False
    limit_gap: bool = False
    breadth_threshold: float = .50
    min_pool: int | None = None  # None preserves P7 defaults


class Signals:
    def __init__(self, bank, eligible, adv):
        self.p = bank.panel
        self.idx = self.p.symbol_index
        self.atr = bank.atr_ref(20)
        self.ma = pd.DataFrame(np.where(self.p.listed,self.p.close,np.nan)).rolling(20).mean().to_numpy()
        self.liquid = eligible & (adv >= 30e9)
        self.slow = pd.DataFrame(np.where(self.p.listed,self.p.close,np.nan)).rolling(50).mean().to_numpy()
        pool = self.liquid & np.isfinite(self.slow)
        self.pool_size = pool.sum(axis=1)
        self.above = ((self.p.close>self.slow) & pool).sum(axis=1)
        self.breadth = self.above/np.maximum(self.pool_size,1)

    def breadth_ok(self, i, threshold=.50, min_pool=10):
        return bool(self.pool_size[i]>=max(1,min_pool) and self.breadth[i]>=threshold)


class TradingRules:
    def __init__(self, signals, settings):
        self.sig = signals
        self.cfg = settings
        self.cost = {}
        self.stop = {}
        self.pending = set()
        self.blocked = 0
        self.retained = 0

    def clear(self, s):
        self.cost.pop(s,None)
        self.stop.pop(s,None)
        self.pending.discard(s)

    def exits(self, i, held):
        if self.cfg.cut_losses:
            for s in held:
                j = self.sig.idx[s]
                if self.sig.p.listed[i,j] and self.sig.p.close[i,j] <= self.stop[s]:
                    self.pending.add(s)
        return self.pending.intersection(held)

    def select(self, i, previous, picks):
        if not self.cfg.keep_winners:
            return picks
        keep = []
        for s in previous:
            j = self.sig.idx[s]
            if (s not in self.pending and self.sig.liquid[i,j] and
                    self.sig.p.close[i,j] > max(self.cost[s],self.sig.ma[i,j])):
                keep.append(s)
        self.retained += len(set(keep)-set(picks))
        return (keep + [s for s in picks if s not in keep])[:5]

    def allow_buy(self, i, s):
        j = self.sig.idx[s]
        close = self.sig.p.close[i,j]
        allowed = True
        if self.cfg.chase_filter:
            allowed = close <= self.sig.ma[i,j]+2*self.sig.atr[i,j]
        if self.cfg.trend:
            allowed = allowed and close > self.sig.ma[i,j] > self.sig.slow[i,j]
        if self.cfg.breadth:
            allowed = allowed and self.sig.breadth_ok(
                i, self.cfg.breadth_threshold, 10 if self.cfg.min_pool is None else self.cfg.min_pool)
        elif self.cfg.min_pool is not None:
            allowed = allowed and self.sig.pool_size[i] >= self.cfg.min_pool
        if not allowed:
            self.blocked += 1
        return bool(allowed)

    def accepts_fill(self, i, s, price):
        """Opening auction only. Reject a simulated fill above the prior close + 0.5 ATR."""
        if not self.cfg.limit_gap:
            return True
        j = self.sig.idx[s]
        if price <= self.sig.p.close[i,j]+.5*self.sig.atr[i,j]:
            return True
        self.blocked += 1
        return False

    def filled(self, i, s, old, delta, flow):
        if old+delta==0:
            self.clear(s)
        elif delta>0:
            self.cost[s]=(self.cost.get(s,0.)*old-flow)/(old+delta)
            if old==0:
                distance=np.clip(2*self.sig.atr[i,self.sig.idx[s]],.04*self.cost[s],.08*self.cost[s])
                self.stop[s]=self.cost[s]-distance


def positions(ledger, panel, sleeve):
    """A trade runs from zero inventory back to zero, including all partial orders."""
    live = {}
    records = []
    for date,s,change,flow,reason in ledger:
        if s not in live:
            if change<=0:
                raise ValueError("Sell before entry")
            live[s]=dict(sleeve=sleeve,symbol=s,entry=date,quantity=0,bought=0.,pnl=0.,orders=0)
        r=live[s]
        r["orders"]+=1
        r["quantity"]+=change
        r["pnl"]+=flow
        if change>0:
            r["bought"]-=flow
        if r["quantity"]<0:
            raise ValueError("Negative inventory")
        if r["quantity"]==0:
            records.append(dict(live.pop(s),exit=date,reason=reason))
    for s,r in live.items():
        r["pnl"]+=r["quantity"]*panel.close[-1,panel.symbol_index[s]]
        records.append(dict(r,exit="",reason="open"))
    return records


def trade_stats(records):
    closed=[r for r in records if r["reason"]!="open"]
    pnl=np.array([r["pnl"] for r in closed])
    gains=pnl[pnl>0].sum()
    losses=-pnl[pnl<0].sum()
    return dict(closed=len(closed),open_positions=len(records)-len(closed),
                win_rate=float(np.mean(pnl>0)) if closed else None,
                profit_factor=float(gains/losses) if losses else None,
                avg_pnl=float(pnl.mean()) if closed else None,
                stops=sum(r["reason"]=="stop" for r in closed),
                realized=float(pnl.sum()),total=float(sum(r["pnl"] for r in records)))
