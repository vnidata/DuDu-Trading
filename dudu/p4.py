"""Ex-post attribution, peak recovery and frozen-position stress for P3."""
import numpy as np
import pandas as pd


def cushion_limit(nav):
    """Exploratory cap: twice the cushion above 75% of the historical peak."""
    return max(0., 2*(nav[-1] - .75*max(nav))/nav[-1])


def episodes(nav, dates):
    """Separate non-overlapping peak-to-recovery intervals, including censored ones."""
    peak = trough = 0
    rows = []

    def record(end, recovered):
        rows.append(dict(peak=dates[peak], trough=dates[trough], depth=nav[trough]/nav[peak]-1,
                         recovery=dates[end] if recovered else None, sessions=end-peak,
                         since_trough=end-trough, required_gain=nav[peak]/nav[end]-1 if not recovered else 0.))

    for i in range(1,len(nav)):
        if nav[i] >= nav[peak]:
            if trough != peak:
                record(i,True)
            peak = trough = i
        elif nav[i] < nav[trough]:
            trough = i
    if peak != trough:
        record(len(nav)-1,False)
    return sorted(rows,key=lambda r:r["depth"])


def stress(nav, cash_fraction, dates, days):
    """Append a hypothetical decline to each historical close, no fills or new cash."""
    nav = np.asarray(nav)
    stock = 1-np.asarray(cash_fraction)
    loss = stock*(1-.93**days)
    drawdown = nav*(1-loss)/np.maximum.accumulate(nav)-1
    i = int(np.argmin(drawdown))
    return dict(date=dates[i], depth=drawdown[i], exposure=stock[i], shock=loss[i],
                max_shock=loss.max(), ending_shock=loss[-1])


def attribution(panel, result, sectors, start):
    """P&L = change in marked value + net execution cash flow per security."""
    days = list(panel.dates.strftime("%Y-%m-%d"))
    pos = {d:i for i,d in enumerate(days)}
    idx = panel.symbol_index
    quantity, flow, costs = (np.zeros(panel.shape) for _ in range(3))
    for date,s,q,cash,reason in result["orders"]:
        t,j = pos[date],idx[s]
        quantity[t,j] += q
        flow[t,j] += cash
        if reason!="haircut":
            costs[t,j] -= cash+q*panel.open[t,j]
    held = quantity.cumsum(axis=0)
    balance = 1e9+flow.sum(axis=1).cumsum()
    if held.min()<0 or balance.min() < -.01:
        raise ValueError("Negative cash or inventory")
    values = np.where(held>0, held*panel.close,0.)
    pnl = np.diff(values,axis=0,prepend=0.)+flow
    nav = np.asarray(result["curve"])
    if not np.allclose(nav,values.sum(axis=1)+balance,rtol=0,atol=.01):
        raise ValueError("Daily NAV mismatch")
    if not np.allclose(pnl.sum(axis=1),np.diff(nav,prepend=1e9),rtol=0,atol=.01):
        raise ValueError("P&L mismatch")
    names = sorted({r[1] for r in result["orders"]})
    cols = [idx[s] for s in names]
    records = {}
    for label,lo,hi in [("full",start,len(days)),("late",1575,len(days))]+[
            (str(y),int(np.searchsorted(days,str(y))),int(np.searchsorted(days,str(y+1))))
            for y in range(2022,2025)]:
        net = pnl[lo:hi,cols].sum(axis=0)
        expense = costs[lo:hi,cols].sum(axis=0)
        exposure = (values[lo:hi,cols]/nav[lo:hi,None]).mean(axis=0)
        table = pd.DataFrame(dict(symbol=names,sector=[sectors[s] for s in names],
                                  net=net,cost=expense,gross=net+expense,avg_weight=exposure))
        grouped = table.groupby("sector",as_index=False).sum(numeric_only=True)
        gain = net[net>0].sum()
        loss = -net[net<0].sum()
        records[label] = dict(first=days[lo],last=days[hi-1],net=net.sum(),cost=expense.sum(),
                              gross=net.sum()+expense.sum(),initial=nav[lo-1],end=nav[hi-1],
                              gains=gain,losses=loss,
                              top3_gain_share=np.sort(net[net>0])[-3:].sum()/gain if gain else 0.,
                              top3_loss_share=-np.sort(net[net<0])[:3].sum()/loss if loss else 0.,
                              symbols=table.sort_values("net").to_dict("records"),
                              sectors=grouped.sort_values("net").to_dict("records"))
    return records
