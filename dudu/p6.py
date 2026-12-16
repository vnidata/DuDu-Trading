"""P6 calendar, signal stability and paired path tests on net portfolio returns."""
from collections import Counter

import numpy as np

from .p3 import POLICIES, exposure, market_state
from .p4 import cushion_limit, stress
from .metrics import equity_metrics


def change_ratio(previous, current):
    """Fraction of previous top-five seats replaced, with vacancies counted."""
    different = total = 0
    for name, before in previous.items():
        a,b = set(before[:5]),set(current[name][:5])
        seats = max(len(a),len(b))
        different += seats-len(a & b)
        total += seats
    return different/max(total,1)


class Adaptive:
    """Decide after close, always using the previous decision as the anchor."""
    def __init__(self):
        self.last = None
        self.budget = None
        self.counts = Counter()

    def __call__(self,i,ranks,prices,nav):
        budget = min(exposure(POLICIES["Combined"],prices,nav)[1],cushion_limit(nav))
        if self.last is None:
            why = "first"
        elif i-self.last<3:
            return False
        elif self.budget-budget >= .10-1e-12:
            why = "risk"
        elif i-self.last>=20:
            why = "timeout"
        elif change_ratio(ranks[self.last],ranks[i]) >= .40:
            why = "rotation"
        else:
            return False
        self.last,self.budget = i,budget
        self.counts[why]+=1
        return True


def combine(parts):
    """Independent accounts. Sum absolute balances, never average returns."""
    curves = np.array([r["curve"] for r in parts])
    nav = curves.sum(axis=0)
    if not np.isclose(nav[0],1e9,rtol=0,atol=.01):
        raise ValueError("Capital mismatch")
    balance = (curves*np.array([r["cash"] for r in parts])).sum(axis=0)
    cash = balance/nav
    if not np.all(np.isfinite(nav)) or np.any(cash< -1e-10) or np.any(cash>1+1e-10):
        raise ValueError("Invalid aggregate cash")
    return nav,cash


def breakdown(panel,parts,benchmark,start=459):
    days=list(panel.dates.strftime("%Y-%m-%d"))
    lookup={day:i for i,day in enumerate(days)}
    nav,cash=combine(parts)
    flows=np.zeros(panel.shape)
    qty=np.zeros(panel.shape)
    costs=np.zeros(len(days))
    turnover=0.
    for part in parts:
        for day,s,q,flow,reason in part["orders"]:
            t,j=lookup[day],panel.symbol_index[s]
            flows[t,j]+=flow
            qty[t,j]+=q
            if reason!="haircut":
                costs[t]-=flow+q*panel.open[t,j]
                turnover+=abs(q*panel.open[t,j])
    held=qty.cumsum(axis=0)
    value=np.where(held>0,held*panel.close,0.)
    pnl=np.diff(value,axis=0,prepend=0.)+flows
    if not np.allclose(pnl.sum(axis=1),np.diff(nav,prepend=1e9),atol=.01,rtol=0):
        raise ValueError("P&L reconciliation")
    if abs(costs.sum()-sum(p["metrics"]["cost"] for p in parts))>.01:
        raise ValueError("Fee reconciliation")
    first=int(np.searchsorted(days,"2022"))
    periods={}
    states=np.asarray([market_state(benchmark[:t])[0] for t in range(first,len(days))])
    daily=pnl.sum(axis=1)
    # Daily arithmetic contribution of the benchmark at yesterday's equity exposure.
    market_pnl=np.zeros(len(days))
    market_pnl[first:]=value[first-1:-1].sum(axis=1)*(benchmark[first:]/benchmark[first-1:-1]-1)
    dates=np.asarray(days)
    masks={"2022-24":dates>="2022","late":dates>=days[1575]}
    for year in ("2022","2023","2024"):
        masks[year]=np.char.startswith(dates,year)
    for name in ("BULL","BEAR","SIDEWAY"):
        masks[name]=np.r_[np.zeros(first,dtype=bool),states==name]
    for label,mask in masks.items():
        net=float(daily[mask].sum())
        cost=float(costs[mask].sum())
        by_symbol=pnl[mask].sum(axis=0)
        periods[label]=dict(net=net,cost=cost,gross=net+cost,sessions=int(mask.sum()),
            market=float(market_pnl[mask].sum()),residual=float(net+cost-market_pnl[mask].sum()),
            exposure=float(1-cash[np.flatnonzero(mask)-1].mean()),
            losses={panel.symbols[j]:float(by_symbol[j]) for j in np.argsort(by_symbol)[:5] if by_symbol[j]<0},
            by_symbol={panel.symbols[j]:float(x) for j,x in enumerate(by_symbol) if x!=0})
    metric=equity_metrics(nav[start:])
    metric.update(cash=float(cash[start:].mean()),fees=costs.sum(),
                  turnover=turnover/2/nav[start:].mean()*252/len(nav[start:]),
                  orders=sum(len(r["orders"]) for r in parts),
                  decisions=sum(len(r["decisions"]) for r in parts),
                  cagr_2022=equity_metrics(nav[first-1:])["cagr"],
                  late=equity_metrics(nav[1574:])["cagr"],
                  stress5=stress(nav[start:],cash[start:],days[start:],5)["depth"],
                  stress10=stress(nav[start:],cash[start:],days[start:],10)["depth"])
    return dict(metrics=metric,periods=periods,nav=nav[start:],cash=cash[start:])


def bootstrap(curves,block=20,paths=10000,seed=20241231,horizons=(252,756)):
    """Uniform phase per path, shared circular blocks across strategies and no refit."""
    rng=np.random.default_rng(seed)
    length=max(horizons)
    returns={k:np.diff(np.log(np.asarray(v)),axis=1) for k,v in curves.items()}
    n=next(iter(returns.values())).shape[1]
    if any(x.shape[1]!=n or not np.isfinite(x).all() for x in returns.values()):
        raise ValueError("Invalid or misaligned paths")
    output={k:{h:[] for h in horizons} for k in curves}
    for lo in range(0,paths,250):
        size=min(250,paths-lo)
        phase=rng.integers(0,10,size=size)
        starts=rng.integers(n,size=(size,(length+block-1)//block))
        days=(starts[:,:,None]+np.arange(block)).reshape(size,-1)[:,:length]%n
        for key,x in returns.items():
            if len(x) not in (1,2,10):
                raise ValueError("Expected one, two or ten phase choices")
            cumulative=np.cumsum(x[(phase%len(x))[:,None],days],axis=1)
            peak=np.maximum(0,np.maximum.accumulate(cumulative,axis=1))
            dd=cumulative-peak
            for h in horizons:
                output[key][h].append(np.column_stack((np.expm1(cumulative[:,h-1]*(252/h)),
                                                      np.expm1(dd[:,:h].min(axis=1)))))
    report={}
    for key,parts in output.items():
        report[key]={}
        for h,batches in parts.items():
            r,d=np.vstack(batches).T
            report[key][h]=dict(p25=float(np.mean(d<-.25)),p_loss=float(np.mean(r<0)),
                median_cagr=float(np.median(r)),p05_cagr=float(np.quantile(r,.05)),
                p95_cagr=float(np.quantile(r,.95)),median_dd=float(np.median(d)),
                p05_dd=float(np.quantile(d,.05)))
    return report
