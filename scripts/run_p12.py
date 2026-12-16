"""P12 standalone, leave-one-out and conditional advisor portfolios."""
from functools import partial

import numpy as np

from run_p7 import RESULTS_DIR, breakdown, inputs, run, table, verify
from dudu.p9 import rising_market
from dudu.p10 import P10Rules, strength
from dudu.p12 import state_weights


def main():
    p2, p5, p6, out = [RESULTS_DIR / (name + "_20241231") for name in ("p2","p5","p6","p12")]
    out.mkdir(exist_ok=True)
    _, bank, panel, active, adv, sig, dates, history, ranks, bench, lookup = inputs(p2,p5,p6)
    rising, strong = rising_market(bench), strength(panel, bench)
    rows, periods = [], []
    for mode in ("impact", "fixed", "adverse"):
        solo = [{} for _ in range(10)]

        def evaluate(label, names, allocator=None):
            parts = []
            for phase in range(10):
                curves = {name: history[name] for name in names} if allocator is None else solo[phase]
                part = run(bank, active, adv, bench, ranks, curves, cycle=10, band=.01,
                           depth=10, mode=mode, offset=phase, initial=2e8, confirmation=2,
                           trade_rules=P10Rules(sig, rising, strong), allocator=allocator)
                verify(panel, part, lookup, initial=2e8)
                if len(names) == 1:
                    solo[phase][names[0]] = part["curve"]
                parts.append(part)
            for phase in range(2):
                result = breakdown(panel, parts[phase::2], bench)
                key = dict(mode=mode, variant=label, phase=phase)
                rows.append(dict(**key, **result["metrics"]))
                for period, data in result["periods"].items():
                    periods.append(dict(**key, period=period, **{k:data[k] for k in
                                        ("sessions","net","gross","cost","market","residual","exposure")}))
            print(mode, label, round(np.mean([r["cagr"] for r in rows[-2:]])*100, 2), flush=True)

        evaluate("QC", list(history))
        for name in history:
            evaluate("solo_" + name, [name])
            if mode == "impact":
                evaluate("omit_" + name, [k for k in history if k != name])
        evaluate("rolling", list(history), partial(state_weights, conditional=False))
        evaluate("state", list(history), state_weights)
    table(out/"summary.csv", rows)
    table(out/"periods.csv", periods)


if __name__ == "__main__":
    main()
