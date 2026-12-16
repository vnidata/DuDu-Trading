"""Run P4 locally. No changes to the closed P3 ledgers or production settings."""
import gzip
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dudu.config import DATA_DIR, RESULTS_DIR, MarketConfig
from dudu.p2 import eligibility
from dudu.p3 import POLICIES, simulate
from dudu.p4 import episodes, stress, attribution, cushion_limit
from dudu.pipeline import build_bank
from dudu.utils import write_json, write_json_gz


def load(path):
    if path.suffix == ".gz":
        with gzip.open(path) as f:
            return json.load(f)
    return json.loads(path.read_bytes())


def main():
    p2,p3,out = [RESULTS_DIR/(s+"_20241231") for s in ("p2","p3","p4")]
    out.mkdir(exist_ok=True)
    sectors_file = DATA_DIR/"universe/p4_sectors.json"
    sectors = load(sectors_file)["mapping"]
    source = DATA_DIR/"universe/listing_episodes.json"
    digest = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for f,h in load(p2/"inputs.json").items():
        if f.endswith(".csv.gz") and digest(DATA_DIR/"raw"/f)!=h:
            raise ValueError(f)
    if digest(source)!=load(p2/"inputs.json")[source.name]:
        raise ValueError("Listing data changed")
    paths = [sectors_file,source,p2/"inputs.json",p2/"signals.json.gz",p2/"curves.json.gz",
             Path(__file__),DATA_DIR.parent/"dudu/p3.py",DATA_DIR.parent/"dudu/p4.py"]
    paths.extend(p3/(k+".json.gz") for k in POLICIES)
    write_json({str(p.resolve().relative_to(DATA_DIR.parent)).replace(chr(92),"/"):digest(p)
                for p in paths},out/"inputs.json",indent=2)
    bank,meta = build_bank(load(p3/"summary.json")["sample"]["symbols"],offline=True)
    p = bank.panel
    active,_,_ = eligibility(p,load(source))
    bench = meta.pop("bench_close")
    curves = load(p2/"curves.json.gz")
    dates = curves.pop("dates")
    start = dates.index("2017-11-02")
    if dates!=list(p.dates.strftime("%Y-%m-%d")) or start!=459 or len(dates)!=2251:
        raise ValueError("Calendar mismatch")
    history = {k:v for k,v in curves.items() if k.endswith("Advisor")}
    book = {int(t):v for t,v in load(p2/"signals.json.gz").items() if int(t)>=start}
    report = {}
    chart = {"dates":dates[start:],"series":{}}
    m = MarketConfig()
    variants = {"base":m, "free":replace(m,commission=0,sell_tax=0,slippage=0),
                "fee":replace(m,commission=.003), "tax":replace(m,sell_tax=.002),
                "slip":replace(m,slippage=.003),
                "high":replace(m,commission=.003,sell_tax=.002,slippage=.003)}
    def evaluate(label,policy,scale=1.,cost="base",signals=None,limit=None):
        result = simulate(bank,active,bench,book if signals is None else signals,
                          history,POLICIES[policy],start=start,market=variants[cost],budget_scale=scale,
                          budget_limit=limit)
        if label in POLICIES:
            original=load(p3/(label+".json.gz"))
            if not np.allclose(result["curve"],original["curve"],rtol=0,atol=.01):
                raise ValueError("P3 replication "+label)
        records = attribution(p,result,sectors,start)
        nav = np.asarray(result["curve"][start:])
        cash = np.asarray(result["cash_ratio"][start:])
        dd = episodes(nav,dates[start:])
        if not np.isclose(dd[0]["depth"],result["metrics"]["max_dd"]):
            raise ValueError("Drawdown mismatch")
        report[label] = dict(metrics=result["metrics"],policy=policy,scale=scale,cost=cost,
                             worst=dd[0],open=next((r for r in dd if not r["recovery"]),None),
                             stress={n:stress(nav,cash,dates[start:],n) for n in (1,3,5,10)},
                             costs=records["full"]["cost"],late_costs=records["late"]["cost"])
        chart["series"][label] = np.round(nav,2)
        write_json_gz(dict(orders=result["orders"],episodes=dd,attribution=records,
                           cash=cash),out/(label+".json.gz"))
        if label=="Combined":
            write_json(records,out/"attribution.json",indent=2)
        print(label,*[round(v*100,2) for v in (result["metrics"]["cagr"],dd[0]["depth"],
              report[label]["stress"][5]["depth"],result["metrics"]["late"]["cagr"])])
        return records
    for k in POLICIES:
        records = evaluate(k,k)
        if k=="Combined":
            top = [r["symbol"] for r in records["full"]["symbols"][-3:]]
    for cost in variants:
        if cost!="base":
            evaluate("Combined_"+cost,"Combined",cost=cost)
    for scale in (.4,.5,.6):
        for cost in ("base","high"):
            evaluate("Cap"+str(int(scale*100))+"_"+cost,"Combined",scale,cost)
    # Ex-post dependence check: move the removed picks' weights to cash.
    modified = {}
    for t,(regime,picks) in book.items():
        modified[t] = (regime,{k:[dict(r,adtv=0.) if r["symbol"] in top else r
                                    for r in rows] for k,rows in picks.items()})
    evaluate("WithoutTop3","Combined",signals=modified)
    for cost in ("base","high"):
        evaluate("Cushion_"+cost,"Combined",cost=cost,limit=cushion_limit)
    write_json(dict(removed=top,results=report),out/"summary.json",indent=2)
    write_json_gz(chart,out/"chart.json.gz")


if __name__=="__main__":
    main()
