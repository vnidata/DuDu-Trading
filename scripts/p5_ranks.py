"""Extend P2 rankings and verify every original top five before using the buffer."""
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dudu.advisors.council import AdvisorCouncil
from dudu.config import DATA_DIR, RESULTS_DIR
from dudu.p2 import eligibility
from dudu.pipeline import build_bank
from dudu.utils import write_json_gz


def compute(offset):
    previous = RESULTS_DIR/"p2_20241231"
    with gzip.open(previous/"signals.json.gz") as f:
        old = json.load(f)
    names = json.loads((previous/"summary.json").read_bytes())["sample"]["symbols"]
    bank, meta = build_bank(names, offline=True)
    p = bank.panel
    episodes = json.loads((DATA_DIR/"universe/listing_episodes.json").read_bytes())
    active, ready, adv = eligibility(p, episodes)
    benchmark = pd.DataFrame(dict(time=p.dates, close=meta["bench_close"]))
    prices = pd.DataFrame(np.where(active & p.listed,p.close,np.nan))
    diff = prices.diff()
    up = diff.clip(lower=0).rolling(14).mean()
    down = (-diff.clip(upper=0)).rolling(14).mean()
    rsi = (100*up/(up+down)).fillna(50)
    rs = prices.pct_change(60,fill_method=None).rank(axis=1,pct=True).fillna(.5)*100
    frames = {}
    for j,s in enumerate(p.symbols):
        frame = pd.DataFrame({k:getattr(p,k)[:,j] for k in ("open","close","high","low","volume")})
        frame["time"], frame["rsi"], frame["rs_rating"] = p.dates,rsi[j],rs[j]
        frames[s] = frame.loc[active[:,j] & p.listed[:,j]].reset_index(drop=True)
    advisors = AdvisorCouncil().advisors
    atr = bank.atr_ref(20)
    ranks = {}
    for t in range(459+offset,len(p.dates)-1,10):
        bm = benchmark.iloc[:t+1]
        available = np.flatnonzero(ready[t] & (adv[t]>=30e9) & (atr[t]>0))
        scores = {type(a).__name__:[] for a in advisors}
        for j in available:
            s = p.symbols[j]
            frame = frames[s]
            hist = frame.iloc[:frame.time.searchsorted(p.dates[t],side="right")]
            for a in advisors:
                score = a.score_symbol(s,hist,benchmark_df=bm)
                if np.isfinite(score) and score > -900:
                    scores[type(a).__name__].append((s,score))
        ranks[t] = {}
        for name,pairs in scores.items():
            ranked = [s for s,_ in sorted(pairs,key=lambda x:-x[1])[:10]]
            if str(t) in old and ranked[:5] != [r["symbol"] for r in old[str(t)][1][name]]:
                raise ValueError((t,name,"P2 mismatch"))
            ranks[t][name] = ranked
    return ranks


def main():
    from concurrent.futures import ProcessPoolExecutor
    ranks = {}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for part in pool.map(compute,range(10)):
            ranks.update(part)
            print("Ranked",len(ranks),"sessions",flush=True)
    write_json_gz(ranks,RESULTS_DIR/"p5_20241231/ranks.json.gz")
    print("Verified",sum((t-459)%10==0 for t in ranks)*7,"P2 rankings")


if __name__=="__main__":
    main()
