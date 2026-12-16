"""Reproduce P3 from the local P2 signal and portfolio files."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dudu.config import DATA_DIR, RESULTS_DIR
from dudu.p2 import eligibility, replay
from dudu.metrics import equity_metrics
from dudu.p3 import POLICIES, simulate, market_state
from dudu.pipeline import build_bank
from dudu.utils import write_json, write_json_gz


def reconcile(p, result):
    index = p.symbol_index
    days = {str(d.date()): i for i,d in enumerate(p.dates)}
    delta = np.zeros(p.shape)
    cash = np.zeros(len(days))
    last_buy = {}
    for day, s, q, amount, reason in result["orders"]:
        t,j = days[day],index[s]
        if q%100 or q*amount >= 0:
            raise ValueError("Order lot or sign")
        if reason != "haircut":
            if q > 0:
                last_buy[s] = t
            elif t-last_buy[s] < 3:
                raise ValueError("Settlement")
            factor = 1.001*1.0015 if q>0 else .999*.9975
            if abs(amount+q*p.open[t,j]*factor) > .01:
                raise ValueError("Cost mismatch")
        delta[t,j] += q
        cash[t] += amount
    balance = 1e9 + cash.cumsum()
    shares = delta.cumsum(axis=0)
    nav = balance+np.nansum(shares*p.close,axis=1)
    if balance.min() < -.01 or shares.min()<0 or not np.allclose(nav,result["curve"],atol=.01,rtol=0):
        raise ValueError("Daily reconciliation")


def main():
    prev = RESULTS_DIR/"p2_20241231"
    out = RESULTS_DIR/"p3_20241231"
    out.mkdir(exist_ok=True)
    episodes_file = DATA_DIR/"universe/listing_episodes.json"
    snapshots = DATA_DIR/"universe/vn100_partial_checks.json"
    episodes = json.loads(episodes_file.read_bytes())
    symbols = sorted({e["ticker"] for e in episodes})
    digest = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    inputs = json.loads((prev/"inputs.json").read_bytes())
    for f in [episodes_file]+[DATA_DIR/"raw"/(s+"_2016.csv.gz") for s in symbols+["VNINDEX"]]:
        if inputs[f.name] != digest(f):
            raise ValueError("P2 input changed: "+f.name)
    bank, meta = build_bank(symbols, offline=True)
    bench = meta.pop("bench_close")
    p = bank.panel
    active, _, _ = eligibility(p, episodes)
    dates = list(p.dates.strftime("%Y-%m-%d"))
    with gzip.open(prev/"curves.json.gz") as stream:
        curves = json.load(stream)
    with gzip.open(prev/"signals.json.gz") as stream:
        book = {int(k):v for k,v in json.load(stream).items()}
    if curves["dates"] != dates or len(dates)!=2251 or len(book)!=220:
        raise ValueError("P2 calendar changed")
    history = {k:v for k,v in curves.items() if k.endswith("Advisor")}
    if len(history)!=7:
        raise ValueError("Missing advisor history")
    checks = []
    for row in json.loads(snapshots.read_bytes()):
        i = dates.index(row["date"])
        observed = set(row["VN30"]+row["VNMidcap"])
        index = p.symbol_index
        missing = sorted(s for s in observed if s not in index or not
                         (active[i,index[s]] and p.listed[i,index[s]]))
        checks.append(dict(date=row["date"], checked=len(observed), missing=missing))
    files = [prev/f for f in ("signals.json.gz","curves.json.gz","inputs.json")]
    files += [snapshots,Path(__file__),DATA_DIR.parent/"dudu/p3.py"]
    write_json({f.name:digest(f) for f in files},out/"inputs.json",indent=2)
    # Verify archived P2 on its own calendar, then restart every P3 portfolio in cash.
    _, control, _ = replay(bank,active,book,"Council")
    if not np.allclose(control,curves["Council"],atol=.01,rtol=0):
        raise ValueError("Council P2 replication failed")
    first = int(np.flatnonzero(np.isfinite(bench))[0])
    start = min(t for t in book if t>=first+49)
    if (first,start)!=(410,459) or not np.all(np.isfinite(bench[first:])):
        raise ValueError("Benchmark coverage changed")
    book = {t:v for t,v in book.items() if t>=start}
    states = [market_state(bench[first:i+1])[0] for i in range(start,len(dates))]
    chart = dict(dates=dates[start:], regimes=states, benchmark=bench[start:]/bench[start]*1e9,
                 curves={}, cash={})
    report = dict(sample=meta, first_benchmark=dates[first], start=dates[start], sessions=len(states),
                  benchmark=equity_metrics(bench[start:]), membership_checks=checks, metrics={})
    for label, policy in POLICIES.items():
        result = simulate(bank, active, bench, book, history, policy, start=start)
        reconcile(p,result)
        chart["curves"][label] = result["curve"][start:]
        chart["cash"][label] = result["cash_ratio"][start:]
        report["metrics"][label] = result["metrics"]
        write_json_gz(result,out/(label+".json.gz"))
        m = result["metrics"]
        print(label,*[round(m[k],4) for k in ("cagr","max_dd","sharpe","avg_cash")],
              round(m["late"]["cagr"],4))
    print(checks)
    write_json(report,out/"summary.json",indent=2)
    write_json_gz(chart,out/"chart.json.gz")


if __name__ == "__main__":
    main()
