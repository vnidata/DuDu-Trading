"""Run fixed-grid P5 comparison and reconcile all generated portfolios."""
import csv
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dudu.config import DATA_DIR, RESULTS_DIR
from dudu.pipeline import build_bank
from dudu.p2 import eligibility
from dudu.p4 import stress
from dudu.p5 import run
from dudu.utils import write_json, write_json_gz


def load(path):
    if path.suffix==".gz":
        with gzip.open(path) as f:
            return json.load(f)
    return json.loads(path.read_bytes())


def verify(panel,result,days,initial=1e9):
    delta = np.zeros(panel.shape)
    flow = np.zeros(len(days))
    index = panel.symbol_index
    friction = 0.
    last = {}
    for day,s,q,amount,reason in result["orders"]:
        t,j = days[day],index[s]
        if q%100 or q*amount>=0:
            raise ValueError("Invalid lot or cash flow")
        if reason!="haircut":
            if q>0:
                last[s]=t
            elif t-last[s]<3:
                raise ValueError("Settlement violation")
            friction -= amount+q*panel.open[t,j]
        delta[t,j]+=q
        flow[t]+=amount
    holdings=delta.cumsum(axis=0)
    cash=initial+flow.cumsum()
    nav=cash+np.nansum(holdings*panel.close,axis=1)
    if holdings.min()<0 or cash.min()<-.01 or abs(friction-result["metrics"]["cost"])>.01:
        raise ValueError("Inventory, cash or cost mismatch")
    if not np.allclose(nav,result["curve"],atol=.01,rtol=0):
        raise ValueError("NAV mismatch")


def main():
    p2,p4,out = [RESULTS_DIR/(k+"_20241231") for k in ("p2","p4","p5")]
    digest = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    source=DATA_DIR/"universe/listing_episodes.json"
    inputs=load(p2/"inputs.json")
    for name,h in inputs.items():
        if name.endswith(".csv.gz") and digest(DATA_DIR/"raw"/name)!=h:
            raise ValueError("Data changed: "+name)
    if digest(source)!=inputs[source.name]:
        raise ValueError("Listing data changed")
    bank,meta=build_bank(load(p2/"summary.json")["sample"]["symbols"],offline=True)
    active,_,adv=eligibility(bank.panel,load(source))
    curves=load(p2/"curves.json.gz")
    dates=curves["dates"]
    if dates!=list(bank.panel.dates.strftime("%Y-%m-%d")) or dates[459]!="2017-11-02":
        raise ValueError("Calendar mismatch")
    history={k:v for k,v in curves.items() if k.endswith("Advisor")}
    ranks={int(k):v for k,v in load(out/"ranks.json.gz").items()}
    old=load(p2/"signals.json.gz")
    for t in range(459,len(dates)-1,10):
        for name in history:
            if ranks[t][name][:5]!=[r["symbol"] for r in old[str(t)][1][name]]:
                raise ValueError("P2 ranking mismatch")
    baseline=load(p4/"chart.json.gz")["series"]
    paths=[source,p2/"inputs.json",p2/"curves.json.gz",p2/"signals.json.gz",p4/"chart.json.gz",
           out/"ranks.json.gz",Path(__file__),Path(__file__).with_name("p5_ranks.py")]
    paths+=list((DATA_DIR.parent/"dudu").glob("p[2345].py"))
    write_json({str(p.resolve().relative_to(DATA_DIR.parent)).replace(chr(92),"/"):digest(p)
                for p in paths},out/"inputs.json",indent=2)
    rows=[]
    days={s:i for i,s in enumerate(dates)}
    def one(protect,cycle,band,depth,mode,offset=0):
        label=f"{'P4' if protect else 'P3'}_{cycle}_{band}_{depth}_{mode}_{offset}"
        r=run(bank,active,adv,meta["bench_close"],ranks,history,cycle,band/10000,depth,mode,protect,offset)
        verify(bank.panel,r,days)
        nav=np.array(r["curve"][459:])
        if (cycle,band,depth,mode,offset)==(10,0,5,"fixed",0):
            key="Cushion_base" if protect else "Combined"
            if not np.allclose(nav,baseline[key],rtol=0,atol=.01):
                raise ValueError("P4 reproduction "+label)
        shocks={f"stress{n}":stress(nav,r["cash"][459:],dates[459:],n)["depth"] for n in (5,10)}
        rows.append(dict(id=label,control="P4" if protect else "P3",cycle=cycle,band_bps=band,
                         depth=depth,mode=mode,offset=offset,**r["metrics"],**shocks))
        write_json_gz(r,out/"runs"/(label+".json.gz"))
    for protect in (True,False):
        for mode in ("fixed","impact","adverse"):
            for cycle,band,depth in itertools.product((10,20,40,60),(0,50,100),(5,8)):
                one(protect,cycle,band,depth,mode)
            print("Reconciled",len(rows),flush=True)
    for cycle in (10,20,40,60):
        for offset in (range(1,10) if cycle==10 else range(5,cycle,5)):
            for band,depth in ((0,5),(100,5),(100,8)):
                one(True,cycle,band,depth,"impact",offset)
    for mode in ("fixed","adverse"):
        for band in (0,100):
            for offset in range(1,10):
                one(True,10,band,5,mode,offset)
    write_json(rows,out/"summary.json",indent=2)
    with (out/"scenarios.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print("Complete",len(rows))


if __name__=="__main__":
    main()
