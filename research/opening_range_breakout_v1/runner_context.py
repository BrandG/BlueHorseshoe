"""Runner-tell hunt on the semis/high-beta cluster via RS / CONTEXT features (all causal).

Universe = the runner-rich, persistence-proven cluster (memory: r=+0.52 across years):
NVDA AMD MRVL MU INTC AVGO TSLA. Question: at the MOMENT of an opening-range breakout, does
context separate the runner (never retests) from the staller?

Three causal features, all knowable at/just-before the breakout bar, signed to the breakout
direction (side_sign = +1 long, -1 short; a feature >0 = "in the breakout's favor"):
  gap_dir  = side_sign * (open - prior_close)/prior_close      # riding the overnight gap?
  rs_dir   = side_sign * (stock_OR_return - spy_OR_return)     # RS vs SPY over the 5-min OR
  mkt_dir  = side_sign * spy_ret_since_open                    # market tailwind at the break
  ctx3     = # of {gap_dir, rs_dir, mkt_dir} that are > 0      # composite context score

rs_dir is measured over the OPENING RANGE (09:30-09:34) ONLY — before the breakout leg fires —
so it captures genuine pre-breakout strength, not a mechanical restatement of the breakout
direction. mkt_dir uses SPY's since-open return at the breakout minute (SPY is not mechanically
tied to the stock's breakout). All strictly causal (no future bars).

    ./run.sh python research/opening_range_breakout_v1/runner_context.py            # full cluster
    ./run.sh python research/opening_range_breakout_v1/runner_context.py NVDA AMD    # subset
    ./run.sh python research/opening_range_breakout_v1/runner_context.py --dump t.csv
"""
import os, sys, json, glob
from collections import defaultdict

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import config as C          # noqa
import data as FD           # noqa
import orb                  # noqa
import analyze_basket as AB  # noqa

SEMIS = ["NVDA", "AMD", "MRVL", "MU", "INTC", "AVGO", "TSLA"]
MARKET = "SPY"
MAX_GAP = 0.25              # drop |gap|>25% as a split/adjustment artifact


def prior_close_map(sym):
    """{trade_date: prior trading day's raw daily close} from {SYM}_DAILY.json (raw, matches intraday)."""
    for d in C.CACHE_DIRS:
        p = os.path.join(d, f"{sym}_DAILY.json")
        if os.path.exists(p):
            ts = json.load(open(p)).get("Time Series (Daily)", {})
            dates = sorted(ts)
            return {dates[i]: float(ts[dates[i - 1]]["4. close"]) for i in range(1, len(dates))}
    return {}


def spy_since_open():
    """{day: {hm: spy_return_since_that_day's_open}} from SPY 1-min bars."""
    out = {}
    for day, bars in FD.load_intraday(MARKET).items():
        bars = sorted(bars)
        open0 = bars[0][1]                          # 09:30 open
        if open0 <= 0:
            continue
        out[day] = {b[0]: (b[4] - open0) / open0 for b in bars}
    return out


def trades(sym, spy, pc):
    rows = []
    for day, bars in sorted(FD.load_intraday(sym).items()):
        s = orb.build_setup(bars)
        if not s:
            continue
        bo, side = orb._breakout(s)
        if bo is None:
            continue
        ta = orb.trace(s, "A")
        if ta.get("status") != "filled":
            continue
        ordered = s["ordered"]
        open0 = ordered[0][1]
        if open0 <= 0 or day not in pc or day not in spy:
            continue
        gap = (open0 - pc[day]) / pc[day]
        if abs(gap) > MAX_GAP:
            continue
        opening = sorted(b for b in bars if orb.OPEN_START <= b[0] <= orb.OPEN_END)
        if len(opening) < 5:
            continue
        stock_or_ret = (opening[-1][4] - opening[0][1]) / opening[0][1]   # OR close vs OR open
        or_hm = opening[-1][0]
        spy_or = spy[day].get(or_hm) or next(
            (v for k, v in sorted(spy[day].items(), reverse=True) if k <= or_hm), None)
        hm = ordered[bo][0]
        # SPY since-open at the breakout minute (fall back to the latest earlier SPY minute)
        spy_ret = spy[day].get(hm)
        if spy_ret is None:
            earlier = [v for k, v in sorted(spy[day].items()) if k <= hm]
            if not earlier:
                continue
            spy_ret = earlier[-1]
        if spy_or is None:
            continue
        ss = 1.0 if side == "LONG" else -1.0
        rows.append(dict(
            sym=sym, day=day, year=day[:4], side=side,
            runner=orb._retest_fill(s, bo, side)[0] is None,
            netA=AB.bps(ta["pnl"], ta["entry"]) - AB.COST_BPS["A"],
            gap_dir=ss * gap, rs_dir=ss * (stock_or_ret - spy_or), mkt_dir=ss * spy_ret,
        ))
    for r in rows:
        r["ctx3"] = sum(1 for f in ("gap_dir", "rs_dir", "mkt_dir") if r[f] > 0)
    return rows


def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                rk[order[k]] = (i + j) / 2.0
            i = j + 1
        return rk
    n = len(xs)
    if n < 3:
        return float("nan")
    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (vx * vy) if vx and vy else float("nan")


def sign_split(rows, feat, label):
    """Runner-rate + netA for feature>0 ('with context') vs <=0 ('against')."""
    pos = [r for r in rows if r[feat] > 0]
    neg = [r for r in rows if r[feat] <= 0]

    def stat(g):
        if not g:
            return "(none)"
        nr = sum(1 for r in g if r["runner"])
        net = [r["netA"] for r in g]
        return f"n={len(g):5}  %run={100*nr/len(g):4.0f}%  avgNetA={sum(net)/len(net):+6.1f} bps"
    print(f"  {label:22}  WITH  {stat(pos)}")
    print(f"  {'':22}  AGNST {stat(neg)}")


def ctx_buckets(rows, label):
    print(f"\n{label}: runner-rate & netA by composite context score (0-3 favorable)")
    print(f"  {'ctx3':>5} {'n':>6} {'%run':>6} {'avgNetA':>9}")
    for c in (0, 1, 2, 3):
        g = [r for r in rows if r["ctx3"] == c]
        if not g:
            print(f"  {c:>5} {0:>6}")
            continue
        nr = sum(1 for r in g if r["runner"])
        net = [r["netA"] for r in g]
        print(f"  {c:>5} {len(g):>6} {100*nr/len(g):>5.0f}% {sum(net)/len(net):>+8.1f}")


def report(rows, label):
    print(f"\n===== {label}: {len(rows)} breakouts =====")
    for feat in ("gap_dir", "rs_dir", "mkt_dir"):
        rho_run = spearman([r[feat] for r in rows], [1.0 if r["runner"] else 0.0 for r in rows])
        rho_net = spearman([r[feat] for r in rows], [r["netA"] for r in rows])
        print(f"  Spearman({feat:8}, runner)={rho_run:+.3f}   ({feat:8}, netA)={rho_net:+.3f}")
    print()
    sign_split(rows, "gap_dir", "gap aligned")
    sign_split(rows, "rs_dir", "RS vs SPY")
    sign_split(rows, "mkt_dir", "market tailwind")
    ctx_buckets(rows, label)


if __name__ == "__main__":
    argv = sys.argv[1:]
    dump = None
    if "--dump" in argv:
        i = argv.index("--dump")
        dump = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    syms = [a for a in argv if not a.startswith("-")] or SEMIS

    spy = spy_since_open()
    allrows = []
    for sym in syms:
        pc = prior_close_map(sym)
        r = trades(sym, spy, pc)
        allrows += r
        print(f"{sym}: {len(r)} breakouts", flush=True)

    if dump:
        with open(dump, "w") as f:
            f.write("sym,day,side,runner,netA_bps,gap_dir,rs_dir,mkt_dir,ctx3\n")
            for r in allrows:
                f.write(f"{r['sym']},{r['day']},{r['side']},{int(r['runner'])},{r['netA']:.1f},"
                        f"{r['gap_dir']:.5f},{r['rs_dir']:.5f},{r['mkt_dir']:.5f},{r['ctx3']}\n")
        print(f"wrote {dump}")

    base = 100 * sum(1 for r in allrows if r["runner"]) / len(allrows) if allrows else 0
    print(f"\nBASE runner rate across cluster: {base:.1f}%")
    report(allrows, "ALL (2025+2026)")
    report([r for r in allrows if r["year"] == "2025"], "2025 (train)")
    report([r for r in allrows if r["year"] == "2026"], "2026 (holdout)")
