"""Offline P6 experiments. Run after P5 with full daily ranks."""
import csv
import hashlib
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dudu.config import DATA_DIR, RESULTS_DIR
from dudu.pipeline import build_bank
from dudu.p2 import eligibility
from dudu.p5 import run
from dudu.p6 import Adaptive, breakdown, bootstrap
from dudu.utils import write_json, write_json_gz
from run_p5 import load,verify


def main():
    p2,p5,out=[RESULTS_DIR/(s+"_20241231") for s in ("p2","p5","p6")]
    out.mkdir(exist_ok=True)
    src=DATA_DIR/"universe/listing_episodes.json"
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for name,h in load(p2/"inputs.json").items():
        if name.endswith(".csv.gz") and digest(DATA_DIR/"raw"/name)!=h:
            raise ValueError(name)
    files=[src,p2/"inputs.json",p2/"curves.json.gz",p2/"summary.json",p5/"ranks.json.gz"]
    for f,h in load(p5/"inputs.json").items():
        if DATA_DIR.parent/f in files and digest(DATA_DIR.parent/f)!=h:
            raise ValueError(f)
    bank,meta=build_bank(load(p2/"summary.json")["sample"]["symbols"],offline=True)
    p=bank.panel
    active,_,adv=eligibility(p,load(src))
    ref=load(p2/"curves.json.gz")
    dates=ref["dates"]
    if list(p.dates.strftime("%Y-%m-%d"))!=dates or dates[459]!="2017-11-02" or dates[-1]!="2024-12-31":
        raise ValueError("Calendar")
    history={k:v for k,v in ref.items() if k.endswith("Advisor")}
    ranks={int(k):v for k,v in load(p5/"ranks.json.gz").items()}
    if len(history)!=7 or set(ranks)!=set(range(459,len(dates)-1)):
        raise ValueError("Missing daily rank data")
    bench=meta.pop("bench_close")
    lookup={d:i for i,d in enumerate(dates)}
    files.extend([Path(__file__),Path(__file__).with_name("run_p5.py")])
    files.extend((DATA_DIR.parent/"dudu").glob("p[23456].py"))
    holdings={}
    rows=[]
    data={}
    def sleeve(n,offset,confirm,adaptive=False):
        name=f"n{n}_o{offset}_c{confirm}_a{int(adaptive)}"
        if name not in holdings:
            schedule=Adaptive() if adaptive else None
            r=run(bank,active,adv,bench,ranks,history,cycle=10,band=.01,depth=5,
                  mode="impact",protect=True,offset=offset,initial=1e9/n,
                  schedule=schedule,confirmation=confirm)
            verify(p,r,lookup,initial=1e9/n)
            if n==1 and not adaptive and confirm==1:
                path=p5/"runs"/f"P4_10_100_5_impact_{offset}.json.gz"
                files.append(path)
                if not np.allclose(r["curve"],load(path)["curve"],rtol=0,atol=.01):
                    raise ValueError("P5 reproduction")
            r["triggers"]=dict(schedule.counts) if adaptive else {}
            r["sleeve"]=name
            write_json_gz(r,out/"ledgers"/(name+".json.gz"))
            holdings[name]=r
        return holdings[name]

    def record(key,phase,parts):
        r=breakdown(p,parts,bench)
        r["parts"]=[v["sleeve"] for v in parts]
        r["triggers"]=parts[0]["triggers"]
        data.setdefault(key,[]).append(r)
        rows.append(dict(strategy=key,phase=phase,**r["metrics"]))
    for strategy,c,a in [("P5",1,False),("Stable",3,False),("Adaptive",1,True),("Both",3,True)]:
        for i in range(10):
            record(strategy,i,[sleeve(1,i,c,a)])
        print(strategy,len(holdings),flush=True)
    for n in (5,10):
        for c in (1,3):
            key=f"Split{n}"+("Stable" if c==3 else "")
            parts=[sleeve(n,i,c) for i in range(10)]
            for i,r in enumerate(parts):
                record("Sync"+key,i,[r]*n)
            for phase in range(10//n):
                record(key,phase,parts[phase::10//n])
            print(key,len(holdings),flush=True)
    write_json({str(f.resolve().relative_to(DATA_DIR.parent)).replace(chr(92),"/"):digest(f)
                for f in files},out/"inputs.json",indent=2)
    with (out/"runs.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    write_json_gz(dict(dates=dates[459:],results=data),out/"results.json.gz")
    curves={k:[r["nav"] for r in v] for k,v in data.items() if not k.startswith("Sync")}
    mc={}
    for block in (20,60):
        mc[block]=bootstrap(curves,block=block)
        print("Monte Carlo",block,flush=True)
    first=int(np.searchsorted(dates[459:],"2022"))
    recent={k:[v[first-1:] for v in group] for k,group in curves.items()}
    mc["recent"]=bootstrap(recent,block=20)
    write_json(mc,out/"monte_carlo.json",indent=2)
    print("Reconciled",len(holdings),"sleeves,",len(rows),"runs")


if __name__=="__main__":
    main()
