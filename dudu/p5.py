"""Turnover experiments on the P3 calendar with P4 risk controls."""
import math
import numpy as np

from .config import MarketConfig
from .execution.holdout import HoldoutLock
from .metrics import equity_metrics
from .p3 import advisor_weights, exposure, POLICIES
from .p4 import cushion_limit


def retain(ranked, incumbents, depth):
    """Keep up to five current advisor picks within the retention band."""
    keep = [s for s in ranked[:depth] if s in incumbents]
    chosen = set((keep+[s for s in ranked if s not in keep])[:5])
    return [s for s in ranked if s in chosen]


def slip(value, adv, mode):
    if mode == "fixed":
        return .001
    if mode not in ("impact","adverse"):
        raise ValueError(mode)
    if not math.isfinite(adv) or adv <= 0:
        return .01
    impact = .0005 + .01*math.sqrt(value/adv)
    return min(.01,impact*(2 if mode=="adverse" else 1))


def affordable(goal, price, cash, adv, mode, commission):
    lo, hi = 0, max(0,goal//100)
    while lo<hi:
        mid = (lo+hi+1)//2
        value = mid*100*price
        if value*(1+slip(value,adv,mode))*(1+commission) <= cash:
            lo = mid
        else:
            hi = mid-1
    return lo*100


def filtered(desired, held, prices, nav, band, budget):
    """Skip small trades except full exits and cuts needed to respect the target budget."""
    if band==0:
        return desired.copy()
    out = desired.copy()
    skipped = []
    for s,q in desired.items():
        old = held.get(s,0)
        if q>0 and abs(q-old)*prices[s] < band*nav:
            out[s] = old
            if old>q:
                skipped.append(s)
    excess = sum(prices[s]*q for s,q in out.items())-budget*nav
    for s in sorted(skipped,key=lambda k:-(held[k]-desired[k])*prices[k]):
        if excess<=0 and held[s]*prices[s]<=.20*nav:
            continue
        excess -= (held[s]-desired[s])*prices[s]
        out[s] = desired[s]
    return out


def run(bank, active, adv, benchmark, ranks, history, cycle=10, band=0., depth=5,
        mode="fixed", protect=True, offset=0, *, initial=1e9, schedule=None, confirmation=1,
        trade_rules=None, allocator=None):
    p = bank.panel
    HoldoutLock().verify_date(p.dates.max())
    start = 459
    if cycle not in (10,20,40,60) or offset not in range(cycle):
        raise ValueError("Invalid calendar")
    if not np.all(np.isfinite(benchmark[start-49:])):
        raise ValueError("Benchmark coverage")
    m = MarketConfig()
    idx = p.symbol_index
    if initial<=0 or confirmation<1:
        raise ValueError("Invalid initial capital or confirmation window")
    cash = initial
    held, last, prior = {}, {}, {}
    nav, orders, fractions, decisions = [], [], [], []
    friction = np.zeros(3)
    notional = 0.
    for t, day in enumerate(p.dates):
        date = str(day.date())
        for s in list(held):
            j = idx[s]
            if not active[t,j]:
                qty = held.pop(s)
                recovery = qty*p.close[t-1,j]*.5
                cash += recovery
                orders.append((date,s,-qty,recovery,"haircut"))
                if trade_rules is not None:
                    trade_rules.clear(s)
        i = t-1
        exits = trade_rules.exits(i,held) if trade_rules is not None and held else set()
        due = i>=start+offset and (i-start-offset)%cycle==0
        if schedule is not None and i>=start+offset:
            due = schedule(i,ranks,benchmark[:t],nav)
        if due:
            state,budget,_,_ = exposure(POLICIES["Combined"],benchmark[:t],nav)
            if protect:
                budget = min(budget,cushion_limit(nav))
            if allocator is None:
                weights = advisor_weights({s:v[start:t] for s,v in history.items()},True)
            else:
                weights = allocator({s:v[:t] for s,v in history.items()}, benchmark[:t])
            targets = {}
            for a,w in weights.items():
                previous = [s for s in prior.get(a,[]) if s in held]
                picks = retain(ranks[i][a],previous,depth)
                if trade_rules is not None:
                    picks = trade_rules.select(i,previous,picks)
                prior[a] = picks
                for s in picks:
                    if confirmation>1 and s not in held and any(
                        day_idx<start or s not in ranks[day_idx][a][:5]
                        for day_idx in range(i-confirmation+1,i)
                    ):
                        continue
                    targets[s] = targets.get(s,0.)+budget*w/len(picks)
            if hasattr(trade_rules, "allocate"):
                targets = trade_rules.allocate(i, targets, budget, ranks[i])
            prices = {s:p.close[i,idx[s]] for s in targets}
            desired = {s:int(min(nav[-1]*min(w,.2),adv[i,idx[s]]*.03)/prices[s]/100)*100
                       for s,w in targets.items()}
            goal = filtered(desired,held,prices,nav[-1],band,budget)
            decisions.append((str(p.dates[i].date()),date,state,budget,
                              sum(goal[s]!=desired[s] for s in desired)))
        elif exits:
            goal = held.copy()
        if due or exits:
            for s in exits:
                goal[s] = 0
            for selling in (True,False):
                for s in list(held) if selling else goal:
                    j = idx[s]
                    delta = goal.get(s,0)-held.get(s,0)
                    price = p.open[t,j]
                    if (not active[t,j] or not p.listed[t,j] or p.volume[t,j]<=0
                            or not price>0 or delta==0 or selling!=(delta<0)):
                        continue
                    if selling:
                        if t-last[s]<3 or not price>bank.floor[t,j]:
                            continue
                        qty = -delta
                    else:
                        if not price<bank.ceiling[t,j]:
                            continue
                        if trade_rules is not None and not trade_rules.allow_buy(i,s):
                            continue
                        qty = affordable(delta,price,cash,adv[i,j],mode,m.commission)
                        if not qty:
                            continue
                    value = qty*price
                    impact = value*slip(value,adv[i,j],mode)
                    amount = value-impact if selling else value+impact
                    if not selling and trade_rules is not None and not trade_rules.accepts_fill(i,s,amount/qty):
                        continue
                    if not selling:
                        last[s] = t
                    fee = amount*m.commission
                    tax = amount*m.sell_tax if selling else 0.
                    friction += (fee,tax,impact)
                    notional += value
                    flow = (amount if selling else -amount)-fee-tax
                    cash += flow
                    change = -qty if selling else qty
                    if trade_rules is not None:
                        trade_rules.filled(i,s,held.get(s,0),change,flow)
                    held[s] = held.get(s,0)+change
                    if not held[s]:
                        del held[s]
                    reason = "stop" if s in exits else ("sell" if selling else "buy")
                    orders.append((date,s,change,flow,reason))
        if cash < -.01:
            raise ValueError("Negative cash")
        nav.append(cash+sum(q*p.close[t,idx[s]] for s,q in held.items()))
        fractions.append(cash/nav[-1])
    curve = np.asarray(nav[start:])
    stats = equity_metrics(curve)
    stats.update(orders=len(orders), turnover=notional/2/curve.mean()*252/len(curve),
                 fee=friction[0], tax=friction[1], slip=friction[2], cost=friction.sum(),
                 cash=np.mean(fractions[start:]), skipped=sum(v[-1] for v in decisions),
                 late_cagr=equity_metrics(np.asarray(nav[1574:]))["cagr"],
                 avg_slip_bps=friction[2]/notional*10000 if notional else 0.)
    return dict(curve=nav,cash=fractions,orders=orders,decisions=decisions,metrics=stats)
