"""Offline, paired advisor comparisons. Signals at close, fills at next open."""
from dataclasses import replace

import numpy as np
import pandas as pd

from .advisors.council import AdvisorCouncil
from .backtest import run_symbol_window
from .config import BacktestConfig, MarketConfig, WalkForwardConfig
from .execution.allocator import DynamicCapitalAllocator
from .execution.holdout import HoldoutLock
from .execution.trailing_stop import DynamicChandelierExit
from .metrics import equity_metrics
from .walkforward import make_folds


def eligibility(panel, episodes, membership=None):
    """Effective HOSE intervals and optional half-open official membership periods."""
    HoldoutLock().verify_date(panel.dates.max())
    active = np.zeros(panel.shape, dtype=bool)
    for row in episodes:
        s = row["ticker"]
        if row["exchange"] != "HOSE" or s not in panel.symbol_index:
            continue
        mask = panel.dates >= pd.Timestamp(row["first_trade_date"])
        if row["last_trade_date"]:
            mask &= panel.dates <= pd.Timestamp(row["last_trade_date"])
        active[:, panel.symbol_index[s]] |= mask
    if membership is not None:
        member = np.zeros_like(active)
        for row in membership:
            start = pd.Timestamp(row["start"])
            end = pd.Timestamp(row["end"]) if row.get("end") else pd.Timestamp.max
            if not start < end:
                raise ValueError("Invalid membership dates")
            if start > panel.dates[-1] or end <= panel.dates[0]:
                continue
            j = panel.symbol_index[row["ticker"]]
            member[:, j] |= (panel.dates >= start) & (panel.dates < end)
        if not member.any(axis=1).all():
            raise ValueError("Incomplete membership calendar")
    else:
        member = np.ones_like(active)
    listed = active & panel.listed
    turnover = pd.DataFrame(np.where(listed, panel.close * panel.volume, 0.0))
    adv = turnover.rolling(60).mean().to_numpy()
    ready = pd.DataFrame(listed).rolling(20).sum().to_numpy() == 20
    return active, member & ready & listed & (panel.volume > 0), adv


def signal_book(bank, benchmark, active, ready, adv, step=10):
    panel = bank.panel
    HoldoutLock().verify_date(panel.dates.max())
    council = AdvisorCouncil()
    atr = bank.atr_ref(20)
    prices = pd.DataFrame(np.where(active & panel.listed, panel.close, np.nan))
    strength = prices.pct_change(60, fill_method=None).rank(axis=1, pct=True) * 100
    diff = prices.diff()
    up = diff.clip(lower=0).rolling(14).mean()
    down = (-diff.clip(upper=0)).rolling(14).mean()
    rsi = 100 * up / (up + down)
    frames = {}
    for j, sym in enumerate(panel.symbols):
        df = pd.DataFrame({k: getattr(panel, k)[:, j] for k in ("open", "close", "high", "low", "volume")})
        df["time"] = panel.dates
        df["rs_rating"] = strength[j].fillna(50)
        df["rsi"] = rsi[j].fillna(50)
        frames[sym] = df.loc[active[:, j] & panel.listed[:, j]].reset_index(drop=True)
    book = {}
    for t in range(59, len(panel.dates)-1, step):
        bm = benchmark.iloc[:t+1]
        regime = council.detect_market_regime(bm)
        names = np.flatnonzero(ready[t] & (adv[t] >= 30e9) & (atr[t] > 0))
        rows = []
        for j in names:
            sym = panel.symbols[j]
            df = frames[sym]
            end = df.time.searchsorted(panel.dates[t], side="right")
            hist = df.iloc[:end]
            scores = [a.score_symbol(sym, hist, benchmark_df=bm) for a in council.advisors]
            valid = [x for x in scores if x > -900 and np.isfinite(x)]
            if valid:
                rows.append(dict(symbol=sym, price=panel.close[t,j], atr=atr[t,j], adtv=adv[t,j],
                                 votes=sum(x > .1 for x in valid), score=sum(valid), scores=scores))
        picks = {}
        for i, a in enumerate(council.advisors):
            pool = [r for r in rows if r["scores"][i] > -900]
            picks[type(a).__name__] = sorted(pool, key=lambda r: -r["scores"][i])[:5]
        picks["Council"] = sorted(rows, key=lambda r: -r["score"])[:5]
        book[t] = regime, picks
    return book


def targets(rows, nav, regime, dynamic):
    if dynamic:
        result = DynamicCapitalAllocator().allocate(nav, rows, regime)
        return {a.symbol: int(a.target_shares) for a in result.allocations if a.target_shares}
    weight = min(.20, (1 - regime["cash_pct"]) / max(1, len(rows)))
    return {r["symbol"]: int(min(nav * weight, r["adtv"] * .03) / r["price"] / 100)*100
            for r in rows}


def replay(bank, active, book, advisor, dynamic=False, stop="none", haircut=.5):
    p = bank.panel
    HoldoutLock().verify_date(p.dates.max())
    m = MarketConfig()
    buy = (1+m.slippage)*(1+m.commission)
    sell = (1-m.slippage)*(1-m.commission-m.sell_tax)
    trail = DynamicChandelierExit(k_trail=2.8 if stop == "trail" else 1e6,
                                  breakeven_gain_pct=np.inf, partial_tp_gain_pct=np.inf)
    atr = bank.atr_ref(20)
    idx = p.symbol_index
    cash = 1e9
    shares, states, last_buy, pending = {}, {}, {}, set()
    curve, ledger = [], []
    turnover = 0.
    for t, day in enumerate(p.dates):
        # A known end of listing is applied only after the last permitted day.
        for s in list(shares):
            j = idx[s]
            if not active[t,j]:
                recovery = shares[s] * p.close[t-1,j] * (1-haircut)
                cash += recovery
                ledger.append((str(day.date()), s, -shares.pop(s), recovery, "haircut"))
                pending.discard(s)
                states.pop(s, None)
        signal = book.get(t-1)
        desired = {}
        if signal:
            regime, picks = signal
            nav = cash + sum(q*p.close[t-1,idx[s]] for s,q in shares.items())
            desired = targets(picks[advisor], nav, regime, dynamic)
        blocked = set(pending)
        for s in list(shares):
            j = idx[s]
            goal = 0 if s in pending else desired.get(s, 0) if signal else shares[s]
            qty = shares[s]-goal
            if qty <= 0 or t-last_buy[s] < 3 or not p.listed[t,j]:
                continue
            price = p.open[t,j]
            if not price > bank.floor[t,j] or p.volume[t,j] <= 0:
                continue
            amount = qty*price*sell
            cash += amount
            turnover += qty*price
            ledger.append((str(day.date()), s, -qty, amount, "stop" if s in pending else "rebalance"))
            shares[s] -= qty
            if not shares[s]:
                del shares[s]
                states.pop(s, None)
                pending.discard(s)
        for s, goal in desired.items():
            j = idx[s]
            if s in blocked or not active[t,j] or not p.listed[t,j] or p.volume[t,j] <= 0:
                continue
            price = p.open[t,j]
            if not 0 < price < bank.ceiling[t,j]:
                continue
            qty = min(goal-shares.get(s,0), int(cash/(price*buy*100))*100)
            if qty <= 0:
                continue
            cash -= qty*price*buy
            turnover += qty*price
            ledger.append((str(day.date()), s, qty, -qty*price*buy, "buy"))
            if stop != "none" and s not in shares:
                states[s] = trail.initialize_position(s, price, atr[t-1,j], qty)
            shares[s] = shares.get(s,0)+qty
            last_buy[s] = t
        for s, state in states.items():
            j = idx[s]
            if s in pending or not p.listed[t,j]:
                continue
            state.shares_remaining = shares[s]
            _, info = trail.update_position(state, p.high[t,j], p.low[t,j], p.close[t,j], atr[t,j])
            if info["action"] == "EXIT_ALL":
                pending.add(s)
        if cash < -.01:
            raise ArithmeticError("Negative cash")
        curve.append(cash + sum(q*p.close[t,idx[s]] for s,q in shares.items()))
    metrics = equity_metrics(np.asarray(curve))
    metrics.update(orders=len(ledger), stops=sum(r[-1]=="stop" for r in ledger),
                   haircuts=sum(r[-1]=="haircut" for r in ledger), open_positions=len(shares),
                   turnover=turnover/np.mean(curve)/2/(len(curve)/252))
    return metrics, curve, ledger


def liquidity(bank):
    HoldoutLock().verify_date(bank.panel.dates.max())
    cfg = BacktestConfig()
    folds = make_folds(bank.n_dates(), WalkForwardConfig())
    output = {}
    for threshold in (30, 10, 0):
        variant = replace(cfg, strategy=replace(cfg.strategy, adv_min=threshold*1e9))
        rows = []
        for sym in bank.panel.symbols:
            for f in folds:
                res = run_symbol_window(bank, sym, f.test_start, f.test_stop, variant)
                rows.append((sym, f.index, len(res.trades), res.metrics["total_return"]))
        output[threshold] = rows
    return output
