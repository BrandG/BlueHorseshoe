"""Plain aggregate of the breakout on real stocks (SPY/QQQ), the thing actually asked about.
$/share, net of a simple round-trip cost. No futures, no jargon."""
import os, sys
from collections import defaultdict
STUDY = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(STUDY, "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "research", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD  # noqa
import orb         # noqa

COST = 0.03  # $/share round-trip (commission + ~1c spread each way); SPY/QQQ are penny-wide

for sym in ("SPY", "QQQ"):
    by_day = FD.load_intraday(sym)
    for version in ("A", "B"):
        pnls, halves = [], defaultdict(list)
        for day, bars in sorted(by_day.items()):
            s = orb.build_setup(bars)
            if not s:
                continue
            o, pnl, reason, side = orb.simulate(s, version)
            if o in ("NEVER_FILLED", "NO_ATR"):
                continue
            pnls.append(pnl)
            halves[day[:4]].append(pnl)
        n = len(pnls)
        if not n:
            continue
        wins = sum(1 for p in pnls if p > 0)
        gross = sum(pnls); net = gross - COST * n
        days_sorted = sorted(pnls)  # not chronological; use year buckets for trend
        print(f"{sym} Ver {version}: {n} mornings, win {100*wins/n:.0f}%, "
              f"avg gross {gross/n:+.3f} $/sh, avg NET {net/n:+.3f} $/sh (after ${COST}/sh), "
              f"total net {net:+.2f} $/sh")
        print("    by year (avg net $/sh):", "  ".join(
            f"{y}:{sum(v)/len(v)-COST:+.3f}" for y, v in sorted(halves.items())))
