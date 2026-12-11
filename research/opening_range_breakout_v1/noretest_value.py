"""Brand's question: do the breakouts that NEVER retest (the ones the retest filter skips) give
more value than they lose? i.e. if we had entered them immediately, would they win or lose?

For every session with a full-bar breakout, classify:
  RETESTED   -> we take it (Version B, enter at the line on the retest)
  NO-RETEST  -> we skip it; counterfactual = enter immediately at the breakout (Version A)
Same trailing-stop exit for both. Report win% and net $/share, pooled and by year.
"""
import os, sys
from collections import defaultdict
STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD  # noqa
import orb         # noqa

COST_B = 0.03   # retest: limit entry (no spread) + market exit
COST_A = 0.04   # immediate: market entry + market exit (one extra spread crossing)
SYMS = ("SPY", "QQQ")


def collect():
    retest, skip = [], []   # (day, pnl_net)
    for sym in SYMS:
        for day, bars in sorted(FD.load_intraday(sym).items()):
            s = orb.build_setup(bars)
            if not s:
                continue
            bo, side = orb._breakout(s)
            if bo is None:
                continue                      # no breakout at all -> no trade either way
            ta, tb = orb.trace(s, "A"), orb.trace(s, "B")
            if ta.get("status") != "filled":
                continue                      # can't size a stop; drop (rare)
            if tb.get("status") == "filled":
                retest.append((day, tb["pnl"] - COST_B))
            else:
                skip.append((day, ta["pnl"] - COST_A))   # counterfactual immediate entry
    return retest, skip


def summarize(label, rows):
    n = len(rows)
    if not n:
        print(f"  {label}: none"); return
    wins = sum(1 for _d, p in rows if p > 0)
    tot = sum(p for _d, p in rows)
    byyr = defaultdict(list)
    for d, p in rows:
        byyr[d[:4]].append(p)
    yr = "  ".join(f"{y}:{sum(v)/len(v):+.3f}" for y, v in sorted(byyr.items()))
    print(f"  {label}: {n} trades  win {100*wins/n:.0f}%  "
          f"total {tot:+.2f} $/sh  avg {tot/n:+.3f} $/sh")
    print(f"      by year (avg $/sh): {yr}")


if __name__ == "__main__":
    retest, skip = collect()
    total = len(retest) + len(skip)
    print(f"Pooled SPY+QQQ, full-bar breakouts: {total}  "
          f"({100*len(retest)/total:.0f}% retest / {100*len(skip)/total:.0f}% no-retest)\n")
    print("WE TAKE (retested, enter at the line):")
    summarize("retest", retest)
    print("\nWE SKIP (no retest) -- what they'd do if entered IMMEDIATELY at the breakout:")
    summarize("skip->immediate", skip)
    tot_skip = sum(p for _d, p in skip)
    print(f"\n>>> The skipped breakouts, if taken immediately, net {tot_skip:+.2f} $/share total.")
    print("    Negative => skipping them ADDS value (they lose more than they give).")
