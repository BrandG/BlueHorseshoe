"""Opening-range Relative Volume (the SSRN 4729284 'stocks in play' construct) as a runner tell.

RV(day) = volume(09:30-09:34) / mean(volume(09:30-09:34) over the PRIOR 14 trading days).
Strictly causal: today's opening volume is known at 09:35 (before any breakout can fire, since
the sim window starts 09:35); the baseline uses prior days only. This is the *daily-scale*
opening-volume abnormality — NOT the causal same-minute RVOL already tested (blank).

Questions:
  1. Time-series: within a name, do high-RV days produce more runners / better Ver A bps?
  2. Cross-sectional: each day, do the top-RV names among that day's breakouts run more?
Both reported with a 2025 (train) / 2026 (holdout) split.

    ./run.sh python research/opening_range_breakout_v1/opening_rv.py            # full universe
    ./run.sh python research/opening_range_breakout_v1/opening_rv.py TSLA NVDA  # subset
    ./run.sh python research/opening_range_breakout_v1/opening_rv.py --dump t.csv  # per-trade csv
"""
import os, sys, glob, json
from collections import defaultdict

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import config as C          # noqa
import data as FD           # noqa
import orb                  # noqa
import analyze_basket as AB  # noqa
import pull_universe as PU   # noqa

RV_MIN_BASE_DAYS = 10        # need >=10 of the prior 14 days to trust the baseline
BUCKETS = [(0, 0.7), (0.7, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 99.0)]


def opening_volume(sym):
    """{day: sum of 09:30-09:34 1-min volume} straight from the cached month JSONs."""
    ov = defaultdict(float)
    seen = set()
    for d in C.CACHE_DIRS:
        for p in glob.glob(os.path.join(d, f"{sym}_2*.json")):
            for stamp, b in json.load(open(p)).get("Time Series (1min)", {}).items():
                day, hm = stamp.split(" ")
                if orb.OPEN_START <= hm <= orb.OPEN_END and stamp not in seen:
                    seen.add(stamp)
                    ov[day] += float(b["5. volume"])
    return dict(ov)


def opening_rv(sym):
    """{day: RV} causal: today's opening volume over the mean of the prior <=14 days' values."""
    ov = opening_volume(sym)
    days = sorted(ov)
    out = {}
    for i, day in enumerate(days):
        base = [ov[d] for d in days[max(0, i - 14):i]]
        if len(base) >= RV_MIN_BASE_DAYS and sum(base) > 0:
            out[day] = ov[day] / (sum(base) / len(base))
    return out


def trades(sym):
    """Per breakout day: dict(sym, day, year, rv, runner, netA_bps). Skips days w/o RV baseline."""
    rv = opening_rv(sym)
    rows = []
    for day, bars in sorted(FD.load_intraday(sym).items()):
        r = rv.get(day)
        if r is None:
            continue
        s = orb.build_setup(bars)
        if not s:
            continue
        bo, side = orb._breakout(s)
        if bo is None:
            continue
        ta = orb.trace(s, "A")
        if ta.get("status") != "filled":
            continue
        runner = orb._retest_fill(s, bo, side)[0] is None      # never retests the line
        rows.append(dict(sym=sym, day=day, year=day[:4], side=side, rv=r, runner=runner,
                         netA=AB.bps(ta["pnl"], ta["entry"]) - AB.COST_BPS["A"]))
    return rows


def bucket_of(rv):
    for lo, hi in BUCKETS:
        if lo <= rv < hi:
            return f"{lo:g}-{hi:g}" if hi < 99 else f">{lo:g}"
    return None


def report_buckets(rows, label):
    print(f"\n{label}  (n={len(rows)})")
    print(f"  {'RV bucket':10} {'n':>5} {'%run':>6} {'avg netA bps':>13} {'win%':>5}")
    for lo, hi in BUCKETS:
        grp = [r for r in rows if lo <= r['rv'] < hi]
        if not grp:
            print(f"  {bucket_of(lo):10} {0:>5}")
            continue
        nrun = sum(1 for r in grp if r["runner"])
        net = [r["netA"] for r in grp]
        w = sum(1 for v in net if v > 0)
        print(f"  {bucket_of(lo):10} {len(grp):>5} {100*nrun/len(grp):>5.0f}% "
              f"{sum(net)/len(net):>+12.1f} {100*w/len(net):>4.0f}%")


def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0
            for k in range(i, j + 1):
                rk[order[k]] = avg
            i = j + 1
        return rk
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (vx * vy) if vx and vy else float("nan")


def report_cross_sectional(rows, label, k=5):
    """Each day: among that day's breakouts, is the top-k by RV richer in runners?"""
    byday = defaultdict(list)
    for r in rows:
        byday[r["day"]].append(r)
    top, rest = [], []
    for day, grp in byday.items():
        if len(grp) < 2 * k:                      # need enough names that day to rank
            continue
        grp.sort(key=lambda r: r["rv"], reverse=True)
        top += grp[:k]
        rest += grp[k:]
    def stat(g):
        if not g:
            return "(none)"
        nrun = sum(1 for r in g if r["runner"])
        net = [r["netA"] for r in g]
        return (f"n={len(g):4}  %run={100*nrun/len(g):3.0f}%  "
                f"avg netA={sum(net)/len(net):+6.1f} bps")
    print(f"\n{label} cross-sectional, top-{k} RV vs rest (days with >={2*k} breakouts)")
    print(f"  top-{k} : {stat(top)}")
    print(f"  rest  : {stat(rest)}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    dump = None
    if "--dump" in argv:
        i = argv.index("--dump")
        dump = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    args = [a for a in argv if not a.startswith("-")]
    syms = args or PU.UNIVERSE
    allrows = []
    for sym in syms:
        try:
            rows = trades(sym)
        except Exception as e:  # noqa
            print(f"{sym}: skipped ({e})")
            continue
        allrows += rows
        print(f"{sym}: {len(rows)} breakout days with RV", flush=True)

    if dump:
        with open(dump, "w") as f:
            f.write("sym,day,side,rv,runner,netA_bps\n")
            for r in allrows:
                f.write(f"{r['sym']},{r['day']},{r['side']},{r['rv']:.3f},"
                        f"{int(r['runner'])},{r['netA']:.1f}\n")
        print(f"wrote {dump}")

    print(f"\n=== FUNNEL: {len(allrows)} breakout trades with a causal RV baseline ===")
    rvs = [r["rv"] for r in allrows]
    runs = [1.0 if r["runner"] else 0.0 for r in allrows]
    nets = [r["netA"] for r in allrows]
    print(f"Spearman(RV, runner) = {spearman(rvs, runs):+.3f}   "
          f"Spearman(RV, netA bps) = {spearman(rvs, nets):+.3f}")

    report_buckets(allrows, "ALL (2025+2026)")
    report_buckets([r for r in allrows if r["year"] == "2025"], "2025 (train)")
    report_buckets([r for r in allrows if r["year"] == "2026"], "2026 (holdout)")
    report_cross_sectional(allrows, "ALL")
    report_cross_sectional([r for r in allrows if r["year"] == "2025"], "2025")
    report_cross_sectional([r for r in allrows if r["year"] == "2026"], "2026")
