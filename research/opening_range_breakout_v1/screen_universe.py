"""Screen the universe for stocks where the breakout genuinely works -- WITH an overfitting guard.
Split each stock's trades into 2025 (train) and 2026 (holdout). A stock only counts as 'real' if
it's positive in BOTH. The key diagnostic is the cross-stock correlation between 2025 and 2026 edge:
if it's ~0, ranking by past performance is noise and 'pick the winners' won't work going forward.

    ./run.sh python research/opening_range_breakout_v1/screen_universe.py            # full universe
    ./run.sh python research/opening_range_breakout_v1/screen_universe.py TSLA NVDA  # subset
"""
import os, sys
STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
import analyze_basket as AB   # noqa
import pull_universe as PU    # noqa


def yr(rows, y):
    v = [b for (yy, b) in rows if yy == y]
    return sum(v) / len(v) if v else None


def pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs) ** 0.5
    vy = sum((y - my) ** 2 for y in ys) ** 0.5
    return cov / (vx * vy) if vx and vy else float("nan")


if __name__ == "__main__":
    syms = [a for a in sys.argv[1:] if not a.startswith("-")] or PU.UNIVERSE
    rows = []
    for sym in syms:
        try:
            r = AB.per_symbol(sym)
        except Exception:  # noqa
            continue
        if not r["nbo"]:
            continue
        rows.append(dict(sym=sym, run=r["nrun"] / r["nbo"] * 100,
                         b25=yr(r["B"], "2025"), b26=yr(r["B"], "2026"),
                         r25=yr(r["RUN"], "2025"), r26=yr(r["RUN"], "2026")))

    ok = [x for x in rows if None not in (x["b25"], x["b26"])]
    ok.sort(key=lambda x: x["b25"], reverse=True)
    print(f"{'sym':6} {'%run':>5}  {'VerB 2025':>9} {'VerB 2026':>9}  {'RUN 2025':>8} {'RUN 2026':>8}  persist?")
    for x in ok:
        persist = "YES" if (x["b25"] > 0 and x["b26"] > 0) else ("neg" if x["b25"] > 0 else "")
        print(f"{x['sym']:6} {x['run']:4.0f}%  {x['b25']:+9.1f} {x['b26']:+9.1f}  "
              f"{x['r25']:+8.0f} {x['r26']:+8.0f}   {persist}")

    b25s = [x["b25"] for x in ok]; b26s = [x["b26"] for x in ok]
    r25s = [x["r25"] for x in ok]; r26s = [x["r26"] for x in ok]
    print(f"\nOVERFITTING CHECK (cross-stock 2025->2026 correlation):")
    print(f"  Version B edge : r = {pearson(b25s, b26s):+.2f}   "
          f"(near 0 => picking past winners is noise)")
    print(f"  Runner payoff  : r = {pearson(r25s, r26s):+.2f}   "
          f"(high => runner size is a stable stock trait)")
    winners = [x["sym"] for x in ok if x["b25"] > 0 and x["b26"] > 0]
    print(f"\nStocks with POSITIVE Version B in BOTH years: {winners or 'NONE'}")
