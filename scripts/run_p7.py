"""Paired entry, retention and exit experiments on the five-sleeve P6 strategy."""
import argparse
import csv
import hashlib
from itertools import product
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dudu.config import DATA_DIR, RESULTS_DIR
from dudu.pipeline import build_bank
from dudu.p2 import eligibility
from dudu.p5 import run
from dudu.p6 import breakdown
from dudu.p7 import Signals, Settings, TradingRules, positions, trade_stats
from dudu.utils import write_json, write_json_gz
from run_p5 import load,verify


def table(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def inputs(p2, p5, p6):
    src=DATA_DIR/"universe/listing_episodes.json"
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for name,h in load(p2/"inputs.json").items():
        if name.endswith(".csv.gz") and digest(DATA_DIR/"raw"/name)!=h:
            raise ValueError(name)
    files=[src,p2/"inputs.json",p2/"curves.json.gz",p2/"summary.json",p5/"ranks.json.gz"]
    for f,h in load(p6/"inputs.json").items():
        if DATA_DIR.parent/f in files and digest(DATA_DIR.parent/f)!=h:
            raise ValueError(f)
    bank,meta=build_bank(load(p2/"summary.json")["sample"]["symbols"],offline=True)
    p=bank.panel
    active,ready,adv=eligibility(p,load(src))
    sig=Signals(bank,ready,adv)
    curves=load(p2/"curves.json.gz")
    dates=curves["dates"]
    if dates!=list(p.dates.strftime("%Y-%m-%d")) or dates[459]!="2017-11-02" or dates[-1]!="2024-12-31":
        raise ValueError("Calendar mismatch")
    history={k:v for k,v in curves.items() if k.endswith("Advisor")}
    ranks={int(k):v for k,v in load(p5/"ranks.json.gz").items()}
    bench=meta.pop("bench_close")
    lookup={d:i for i,d in enumerate(dates)}
    return files, bank, p, active, adv, sig, dates, history, ranks, bench, lookup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--p8", action="store_true", help="Isolate pool size and breadth effects")
    parser.add_argument("--p9", action="store_true", help="Compare P9 entry, retention and exit rules")
    parser.add_argument("--p10", action="store_true", help="Test strength, confirmation and recovery")
    parser.add_argument("--p11", action="store_true", help="Test winner scaling, retention and consensus")
    args = parser.parse_args()
    if sum((args.p8, args.p9, args.p10, args.p11)) > 1:
        parser.error("Choose a single experiment")
    p2,p5,p6,out=[RESULTS_DIR/(s+"_20241231") for s in ("p2","p5","p6","p11" if args.p11 else "p10" if args.p10 else "p9" if args.p9 else "p8" if args.p8 else "p7")]
    out.mkdir(exist_ok=True)
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    files,bank,p,active,adv,sig,dates,history,ranks,bench,lookup = inputs(p2,p5,p6)
    files.extend([Path(__file__),Path(__file__).with_name("run_p5.py")])
    files.extend((DATA_DIR.parent/"dudu").glob("p[234567].py"))
    rows,stats,output=[],[],{}
    configs={"".join(x for x,used in zip("BHS",flags) if used) or "P6":Settings(*flags)
             for flags in product((False,True),repeat=3)}
    configs.update({"".join(x for x,used in zip("TWG",flags) if used):Settings(
        trend=flags[0],breadth=flags[1],limit_gap=flags[2])
        for flags in product((False,True),repeat=3) if any(flags)})
    configs.update({f"W{x}":Settings(breadth=True,breadth_threshold=x/100) for x in (45,55)})
    if args.p8:
        configs = {
            "P6": Settings(),
            "N10": Settings(min_pool=10),
            "B50": Settings(breadth=True, min_pool=1),
            "W": Settings(breadth=True),
            "W45": configs["W45"],
            "W55": configs["W55"],
        }
    if args.p9 or args.p10 or args.p11:
        from dudu.p9 import P9Rules, rising_market
        files.append(DATA_DIR.parent/"dudu/p9.py")
        rising = rising_market(bench)
        configs = {"W" + "".join(c for c, on in zip("BHS", flags) if on): flags
                   for flags in product((False, True), repeat=3)}
    if args.p10 or args.p11:
        from dudu.p10 import P10Rules, strength, recovery
        files.append(DATA_DIR.parent/"dudu/p10.py")
        strong = strength(p, bench)
        rebound = recovery(sig, bench) & ~rising
        configs = {"WBHS" + "".join(c for c, on in zip("QCR", flags) if on): flags
                   for flags in product((False, True), repeat=3)}
    if args.p11:
        from dudu.p11 import P11Rules
        files.append(DATA_DIR.parent/"dudu/p11.py")
        configs = {"QC" + "".join(c for c, on in zip("AHT", flags) if on): flags
                   for flags in product((False, True), repeat=3)}
        configs["QCTN"] = (False, False, True, True)
    attribution = []
    annual = []
    table(out/"breadth.csv",[dict(signal=dates[i],execution=dates[i+1],
        eligible=int(sig.pool_size[i]),above_ma50=int(sig.above[i]),breadth=sig.breadth[i],
        allow_buy=sig.breadth_ok(i)) for i in range(459,len(dates)-1)])
    for mode in ("impact","fixed","adverse"):
        for label,settings in configs.items():
            if label in ("W45","W55") and mode!="impact":
                continue
            parts=[]
            for phase in range(10):
                depth = 5
                confirmation = 1
                if args.p11:
                    depth, confirmation = 10, 2
                    rules = P11Rules(sig, rising, strong, *settings)
                elif args.p10:
                    quality, confirm, recover = settings
                    depth = 10
                    confirmation = 2 if confirm else 1
                    rules = P10Rules(sig, rising | rebound if recover else rising,
                                     strong if quality else None)
                elif args.p9:
                    buy, hold, sell = settings
                    rules = P9Rules(sig, rising, buy, sell)
                    depth = 10 if hold else 5
                else:
                    rules=TradingRules(sig,settings)
                result=run(bank,active,adv,bench,ranks,history,cycle=10,band=.01,depth=depth,
                           mode=mode,protect=True,offset=phase,initial=2e8,trade_rules=rules,confirmation=confirmation)
                verify(p,result,lookup,initial=2e8)
                if mode=="impact" and label=="P6":
                    path=p6/"ledgers"/f"n5_o{phase}_c1_a0.json.gz"
                    files.append(path)
                    prior=load(path)
                    if not np.allclose(result["curve"],prior["curve"],atol=.01,rtol=0):
                        raise ValueError("P6 replication")
                if args.p10 and mode == "impact":
                    result["reentries"] = sum(reason == "buy" and rebound[lookup[day]-1]
                                              for day, _, _, _, reason in result["orders"])
                result.update(blocked=rules.blocked,retained=rules.retained)
                parts.append(result)
                stats.append(dict(mode=mode,variant=label,offset=phase,**result["metrics"]))
            for i in range(2):
                group=parts[i::2]
                r=breakdown(p,group,bench)
                if args.p9 or args.p10 or args.p11:
                    for period, data in r["periods"].items():
                        attribution.append(dict(mode=mode, variant=label, phase=i, period=period,
                            **{k:data[k] for k in ("net","gross","cost","market","residual","exposure")}))
                if args.p8 or args.p9 or args.p10 or args.p11:
                    nav = np.asarray(r["nav"])
                    years = np.array([int(d[:4]) for d in dates[459:]])
                    for year in (2022, 2023, 2024):
                        a, b = np.flatnonzero(years == year)[[0, -1]]
                        path = nav[a-1:b+1]
                        annual.append(dict(mode=mode, variant=label, phase=i, year=year,
                                           net_return=path[-1]/path[0]-1,
                                           max_dd=(path/np.maximum.accumulate(path)-1).min()))
                records=[item for j,part in enumerate(group) for item in positions(part["orders"],p,i+j*2)]
                if mode=="impact" and label in ("P6","W","TW","WBHS"):
                    for record in records:
                        day=lookup[record["entry"]]-1
                        record.update(signal=dates[day],breadth=sig.breadth[day])
                    table(out/f"{label}_trades_{i}.csv",records)
                trade=trade_stats(records)
                if abs(trade["total"]+1e9-r["nav"][-1])>.01:
                    raise ValueError("Closed + open P&L")
                key=f"{mode}_{label}_{i}"
                rows.append(dict(id=key,mode=mode,variant=label,phase=i,**r["metrics"],**trade,
                                 blocked=sum(v["blocked"] for v in group),
                                 retained=sum(v["retained"] for v in group)))
                if args.p10:
                    rows[-1]["recovery_buys"] = (sum(v["reentries"] for v in group)
                                                  if mode == "impact" else None)
                output[key]=r
                write_json_gz(dict(trades=records,orders=[v["orders"] for v in group]),out/"runs"/(key+".json.gz"))
            print(mode,label,round(np.mean([v["cagr"] for v in rows[-2:]])*100,2),flush=True)
    if args.p8 or args.p9 or args.p10 or args.p11:
        table(out/"annual.csv",annual)
    if args.p9 or args.p10 or args.p11:
        table(out/"attribution.csv", attribution)
    table(out/"summary.csv",rows)
    table(out/"sleeves.csv",stats)
    write_json_gz(dict(dates=dates[459:],results=output),out/"results.json.gz")
    write_json({str(f.resolve().relative_to(DATA_DIR.parent)).replace(chr(92),"/"):digest(f)
                for f in files},out/"inputs.json",indent=2)


if __name__=="__main__":
    main()
