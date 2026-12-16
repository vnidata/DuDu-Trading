"""Run paired experiments on local pre-holdout data only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dudu.config import DATA_DIR, RESULTS_DIR
from dudu.pipeline import build_bank
from dudu.p2 import eligibility, signal_book, replay, liquidity
from dudu.utils import write_json, write_json_gz


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=RESULTS_DIR/"p2_20241231")
    ap.add_argument("--membership", type=Path)
    args = ap.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    source = DATA_DIR/"universe/listing_episodes.json"
    episodes = json.loads(source.read_bytes())
    membership = json.loads(args.membership.read_bytes()) if args.membership else None
    symbols = sorted({e["ticker"] for e in episodes})
    static = json.loads((DATA_DIR/"manifest.json").read_bytes())["symbols"]
    files = [DATA_DIR/"raw"/f"{s}_2016.csv.gz" for s in symbols+["VNINDEX"]]
    files.extend([source, DATA_DIR/"manifest.json", Path(__file__), DATA_DIR.parent/"dudu/p2.py"])
    if args.membership:
        files.append(args.membership)
    hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    write_json(hashes, out/"inputs.json", indent=2)
    bank, meta = build_bank(symbols, offline=True)
    p = bank.panel
    benchmark = pd.DataFrame({"time":p.dates, "close":meta.pop("bench_close")})
    active, ready, adv = eligibility(p, episodes, membership)
    print("Scoring", meta["n_symbols"], meta["n_sessions"], flush=True)
    book = signal_book(bank, benchmark, active, ready, adv)
    summary = {"sample":meta, "membership":"intervals" if membership else "listing_proxy",
               "experiments":{}, "liquidity":{}}
    write_json_gz(book, out/"signals.json.gz")
    curves = {"dates": list(p.dates.strftime("%Y-%m-%d"))}
    def run(label, name, signals, dynamic=False, stop="none"):
        metrics, curves[label], ledger = replay(bank, active, signals, name, dynamic, stop)
        summary["experiments"][label] = metrics
        write_json_gz(ledger, out/(label+".json.gz"))
        print(label, round(metrics["cagr"],4), metrics["orders"], flush=True)
    for name in next(iter(book.values()))[1]:
        run(name, name, book)
    for dyn in [False, True]:
        for stop in ["none","fixed","trail"]:
            if dyn or stop != "none":
                run(("Dynamic" if dyn else "Equal")+"_"+stop, "Council", book, dyn, stop)
    write_json(summary, out/"summary.json", indent=2)
    if membership is None:
        mask = np.isin(p.symbols, static)
        control = signal_book(bank, benchmark, active & mask, ready & mask, adv)
        run("Static_Council", "Council", control)
    write_json_gz(curves, out/"curves.json.gz")
    base, _ = build_bank(static, offline=True)
    rows = liquidity(base)
    write_json_gz(rows, out/"liquidity.json.gz")
    for k, records in rows.items():
        returns = [r[3] for r in records if r[2]]
        summary["liquidity"][k] = dict(folds=len(records), traded=len(returns),
            newly_active=sum(not b[2] and bool(r[2]) for b,r in zip(rows[30],records)),
            no_longer_active=sum(bool(b[2]) and not r[2] for b,r in zip(rows[30],records)),
            median_traded=float(np.median(returns)) if returns else None,
            mean_all=float(np.mean([r[3] for r in records])))
    write_json(summary, out/"summary.json", indent=2)
    print("Complete", flush=True)


if __name__ == "__main__":
    main()
