"""Causal allocation rules for the offline P3 experiment."""
from dataclasses import dataclass
from collections import defaultdict

import numpy as np

from .config import MarketConfig
from .execution.holdout import HoldoutLock
from .metrics import equity_metrics


@dataclass(frozen=True)
class Policy:
    selection: str = "equal"
    regime: bool = True
    volatility: bool = False
    protect: bool = False


POLICIES = {
    "P2_Council": Policy("council"),
    "Constant": Policy(regime=False),
    "Equal": Policy(),
    "Momentum": Policy("momentum"),
    "Vol": Policy(volatility=True),
    "Guard": Policy(protect=True),
    "Combined": Policy("momentum", volatility=True, protect=True),
    "Equal_defense": Policy(volatility=True, protect=True),
}


def market_state(close):
    if len(close) < 50:
        return "NEUTRAL", .80
    fast, slow = np.mean(close[-20:]), np.mean(close[-50:])
    if close[-1] < slow and fast < slow:
        return "BEAR", .30
    if close[-1] > slow and fast > slow:
        return "BULL", .95
    return "SIDEWAY", .70


def advisor_weights(history, momentum):
    names = list(history)
    weights = np.ones(len(names))
    if momentum and min(map(len, history.values())) >= 127:
        scores = np.array([v[-1]/v[-127]-1 for v in history.values()])
        # Ties share their average rank. Scores and weights use only realized NAV.
        weights = np.array([1 + (scores < x).sum() + ((scores == x).sum()-1)/2
                            for x in scores], dtype=float)
    return dict(zip(names, weights / weights.sum()))


def exposure(policy, prices, nav):
    state, cap = market_state(prices)
    budget = cap if policy.regime else .95
    vol = float(np.std(np.diff(np.log(prices[-21:])), ddof=1)*np.sqrt(252)) if len(prices)>20 else 0.
    if policy.volatility and vol > .15:
        budget *= .15/vol
    peak = max(nav[-63:])
    drawdown = (peak - nav[-1])/peak
    if policy.protect:
        if drawdown >= .15:
            budget *= .25
        elif drawdown >= .10:
            budget *= .5
    return state, budget, vol, drawdown


def security_weights(picks, weights, budget, council=False):
    output = defaultdict(float)
    groups = {"Council": 1.0} if council else weights
    for key, share in groups.items():
        for row in picks[key]:
            output[row["symbol"]] += budget * share / len(picks[key])
    return {s: min(w,.20) for s,w in output.items()}


def simulate(bank, active, benchmark, book, history, policy, start=0, *,
             market=None, budget_scale=1.0, budget_limit=None):
    p = bank.panel
    HoldoutLock().verify_date(p.dates.max())
    valid = benchmark[max(0,start-49):]
    if len(benchmark) != len(p.dates) or not np.all(np.isfinite(valid) & (valid > 0)):
        raise ValueError("Missing benchmark prices")
    if not 0 <= budget_scale <= 1:
        raise ValueError("Budget scale must be between zero and one")
    market = market or MarketConfig()
    buy = (1+market.slippage)*(1+market.commission)
    sell = (1-market.slippage)*(1-market.commission-market.sell_tax)
    cash = 1e9
    holdings, last_buy = {}, {}
    orders, curve, decisions, cash_ratio = [], [], [], []
    idx = p.symbol_index
    for t, day in enumerate(p.dates):
        date = str(day.date())
        for s in list(holdings):
            j = idx[s]
            if not active[t,j]:
                qty = holdings.pop(s)
                recovery = qty*p.close[t-1,j]*.5
                cash += recovery
                orders.append((date,s,-qty,recovery,"haircut"))
        if t-1 >= start and t-1 in book:
            regime, picks = book[t-1]
            state, budget, vol, dd = exposure(policy, benchmark[:t], curve)
            budget *= budget_scale
            if budget_limit is not None:
                budget = min(budget, budget_limit(curve))
            if state != regime["regime"]:
                raise ValueError("Regime mismatch on "+date)
            weights = advisor_weights({s: v[start:t] for s,v in history.items()},
                                      policy.selection == "momentum")
            targets = security_weights(picks, weights, budget, policy.selection=="council")
            info = {r["symbol"]:r for rows in picks.values() for r in rows}
            desired = {s: int(min(curve[-1]*w, .03*info[s]["adtv"])/info[s]["price"]/100)*100
                       for s,w in targets.items()}
            decisions.append(dict(signal=str(p.dates[t-1].date()), execution=date, regime=state,
                                  budget=budget, volatility=vol, drawdown=dd, targets=targets,
                                  advisors=weights if policy.selection!="council" else {}))
            for s in list(holdings):
                j = idx[s]
                qty = holdings[s]-desired.get(s,0)
                price = p.open[t,j]
                if (qty <= 0 or t-last_buy[s] < 3 or not p.listed[t,j] or
                        not price > bank.floor[t,j] or p.volume[t,j] <= 0):
                    continue
                amount = qty*price*sell
                cash += amount
                orders.append((date,s,-qty,amount,"sell"))
                holdings[s] -= qty
                if not holdings[s]:
                    del holdings[s]
            for s, target in desired.items():
                j = idx[s]
                price = p.open[t,j]
                if (not active[t,j] or not p.listed[t,j] or p.volume[t,j] <= 0
                        or not 0 < price < bank.ceiling[t,j]):
                    continue
                qty = min(target-holdings.get(s,0), int(cash/(price*buy*100))*100)
                if qty > 0:
                    amount = qty*price*buy
                    cash -= amount
                    orders.append((date,s,qty,-amount,"buy"))
                    holdings[s] = holdings.get(s,0)+qty
                    last_buy[s] = t
        if cash < -.01:
            raise ArithmeticError("Negative cash")
        curve.append(cash+sum(q*p.close[t,idx[s]] for s,q in holdings.items()))
        cash_ratio.append(cash/curve[-1])
    nav = np.asarray(curve)
    metrics = equity_metrics(nav[start:])
    metrics.update(orders=len(orders), avg_cash=float(np.mean(cash_ratio[start:])),
                   final_nav=curve[-1], late=equity_metrics(nav[1574:]),
                   turnover=sum(abs(r[3]) for r in orders)/2/np.mean(nav[start:])*252/len(nav[start:]))
    return dict(metrics=metrics, curve=curve, cash_ratio=cash_ratio, orders=orders, decisions=decisions)
