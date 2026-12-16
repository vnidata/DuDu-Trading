"""P13 paired sideways-market experiments and retrospective entry cohorts."""
from collections import defaultdict
from itertools import product

import numpy as np

from run_p7 import RESULTS_DIR, breakdown, inputs, run, table, verify
from dudu.p3 import market_state
from dudu.p7 import positions
from dudu.p9 import rising_market
from dudu.p10 import strength
from dudu.p13 import P13Rules, breakout_level, breakout_outcome, sideways_sessions


def entry_cohorts(panel, benchmark, lookup, levels, group):
    cohorts = defaultdict(list)
    for sleeve, part in enumerate(group):
        for trade in positions(part["orders"], panel, sleeve):
            if trade["entry"] < "2022-01-01":
                continue
            signal = lookup[trade["entry"]] - 1
            state = market_state(benchmark[max(0, signal-49):signal+1])[0]
            label = breakout_outcome(panel, levels, signal, trade["symbol"])
            cohorts[state, label].append(trade)
    for (state, label), trades in sorted(cohorts.items()):
        yield dict(state=state, breakout=label, positions=len(trades),
                   losing=sum(t["pnl"] < 0 for t in trades),
                   open_at_end=sum(t["reason"] == "open" for t in trades),
                   pnl=sum(t["pnl"] for t in trades),
                   cost_basis=sum(t["bought"] for t in trades))


def sideways_pnl_by_origin(panel, lookup, sideways, group):
    """Attribute each sideways day's P&L to the episode's entry state."""
    totals = defaultdict(float)
    for part in group:
        daily_orders = defaultdict(list)
        for order in part["orders"]:
            daily_orders[lookup[order[0]]].append(order)
        held = {}
        for day in range(1, len(panel.dates)):
            prior = held.copy()
            flows = defaultdict(float)
            origins = {}
            for _, symbol, delta, flow, _ in daily_orders.get(day, ()):
                quantity, opened = held.get(symbol, (0, day))
                origins[symbol] = opened
                flows[symbol] += flow
                if quantity + delta:
                    held[symbol] = (quantity + delta, opened)
                else:
                    held.pop(symbol)
            if panel.dates[day].year < 2022 or not sideways[day-1]:
                continue
            for symbol in prior.keys() | held.keys() | flows.keys():
                old_quantity, opened = prior.get(symbol, (0, origins.get(symbol)))
                quantity = held.get(symbol, (0, None))[0]
                j = panel.symbol_index[symbol]
                old_value = old_quantity * panel.close[day-1, j] if old_quantity else 0.
                value = quantity * panel.close[day, j] if quantity else 0.
                label = "opened_sideways" if sideways[opened-1] else "opened_other_state"
                totals[label] += value - old_value + flows[symbol]
    return totals


def main():
    p2, p5, p6, out = [RESULTS_DIR / (name + "_20241231") for name in ("p2","p5","p6","p13")]
    out.mkdir(exist_ok=True)
    _, bank, panel, active, adv, sig, _, history, ranks, bench, lookup = inputs(p2,p5,p6)
    rising, strong = rising_market(bench), strength(panel, bench)
    sideways, levels = sideways_sessions(bench), breakout_level(panel)
    rows, periods, cohorts, origins = [], [], [], []
    for mode in ("impact", "fixed", "adverse"):
        for flags in product((False, True), repeat=3):
            label = "QC" + "".join(letter for letter, enabled in zip("BTE", flags) if enabled)
            parts = []
            for offset in range(10):
                rules = P13Rules(sig, rising, strong, sideways, levels, *flags)
                part = run(bank, active, adv, bench, ranks, history, cycle=10, band=.01,
                           depth=10, mode=mode, offset=offset, initial=2e8, confirmation=2,
                           trade_rules=rules)
                verify(panel, part, lookup, initial=2e8)
                part["blocked"] = rules.blocked
                parts.append(part)
            for phase in range(2):
                group = parts[phase::2]
                result = breakdown(panel, group, bench)
                key = dict(mode=mode, variant=label, phase=phase)
                exits = sum(order[-1] == "stop" for part in group for order in part["orders"])
                rows.append(dict(**key, **result["metrics"],
                                 blocked=sum(part["blocked"] for part in group), stop_fills=exits))
                for period, data in result["periods"].items():
                    periods.append(dict(**key, period=period, **{k:data[k] for k in
                                        ("sessions","net","gross","cost","market","residual","exposure")}))
                if mode == "impact" and label == "QC":
                    cohorts.extend(dict(**key, **r) for r in entry_cohorts(panel, bench, lookup, levels, group))
                    totals = sideways_pnl_by_origin(panel, lookup, sideways, group)
                    if abs(sum(totals.values()) - result["periods"]["SIDEWAY"]["net"]) > .01:
                        raise ValueError("Entry state attribution does not reconcile")
                    origins.extend(dict(**key, origin=origin, net=net) for origin, net in sorted(totals.items()))
            print(mode, label, round(np.mean([r["cagr"] for r in rows[-2:]])*100, 2), flush=True)
    table(out/"summary.csv", rows)
    table(out/"periods.csv", periods)
    table(out/"entry_cohorts.csv", cohorts)
    table(out/"sideways_origin.csv", origins)


if __name__ == "__main__":
    main()
