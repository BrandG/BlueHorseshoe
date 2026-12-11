"""Per-symbol breakout report, normalized to BASIS POINTS of price (comparable across a $700
TSLA and a $250 IBM). For each name: how many breakouts, what % RUN (never retest) vs STALL,
and the net edge of Version A (immediate, all), Version B (retest), and runners-only (immediate).

    ./run.sh python research/opening_range_breakout_v1/analyze_basket.py TSLA NVDA AMD AAPL META IBM
    ./run.sh python research/opening_range_breakout_v1/analyze_basket.py            # ETF baseline
"""
import os, sys
from collections import defaultdict
STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD  # noqa
import orb         # noqa

COST_BPS = {"A": 3.0, "B": 2.0, "run": 3.0}   # round-trip cost, bps of price (A/runners market; B limit)


def bps(pnl, entry):
    return pnl / entry * 1e4


def per_symbol(sym):
    A, B, RUN = [], [], []          # each: (year, net_bps)
    nbo = nrun = 0
    for day, bars in sorted(FD.load_intraday(sym).items()):
        s = orb.build_setup(bars)
        if not s:
            continue
        bo, side = orb._breakout(s)
        if bo is None:
            continue
        ta, tb = orb.trace(s, "A"), orb.trace(s, "B")
        if ta.get("status") != "filled":
            continue
        nbo += 1
        y = day[:4]
        A.append((y, bps(ta["pnl"], ta["entry"]) - COST_BPS["A"]))
        if tb.get("status") == "filled":
            B.append((y, bps(tb["pnl"], tb["entry"]) - COST_BPS["B"]))
        else:
            nrun += 1
            RUN.append((y, bps(ta["pnl"], ta["entry"]) - COST_BPS["run"]))
    return dict(nbo=nbo, nrun=nrun, A=A, B=B, RUN=RUN)


def line(label, rows):
    if not rows:
        return f"    {label:16}: (none)"
    n = len(rows)
    net = sum(v for _y, v in rows)
    w = sum(1 for _y, v in rows if v > 0)
    byy = defaultdict(list)
    for y, v in rows:
        byy[y].append(v)
    yr = " ".join(f"{y}:{sum(v)/len(v):+.0f}" for y, v in sorted(byy.items()))
    return (f"    {label:16}: {n:4} trades  win {100*w/n:2.0f}%  avg {net/n:+5.1f} bps  "
            f"total {net:+6.0f} bps   [{yr}]")


if __name__ == "__main__":
    syms = [a for a in sys.argv[1:] if not a.startswith("-")] or ["SPY", "QQQ", "IWM"]
    print("Breakout by symbol, net of cost, in basis points of price. "
          "(avg bps per trade; year = avg bps that year)\n")
    for sym in syms:
        try:
            r = per_symbol(sym)
        except Exception as e:  # noqa
            print(f"{sym}: skipped ({e})"); continue
        if not r["nbo"]:
            print(f"{sym}: no data"); continue
        print(f"{sym}:  {r['nbo']} breakouts, {100*r['nrun']/r['nbo']:.0f}% RUN (never retest)")
        print(line("Ver A immediate", r["A"]))
        print(line("Ver B retest", r["B"]))
        print(line("RUNNERS (immed)", r["RUN"]))
        print()
