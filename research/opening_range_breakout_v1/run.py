"""Stage 1 backtest: opening-range BREAKOUT on REAL micro-futures 1-min bars, roll-stitched.

Runs fully OFFLINE from the fade study's cache (research/opening_range_fade_v1/.cache), which
already holds real MNQ/MES/M2K 1-min bars across every quarterly roll 2024-07..2026-06. No IB
Gateway needed. Roll windows are reconstructed offline from the cached contract codes (quarterly
cycle, roll ~8 calendar days before the 3rd-Friday expiry), mirroring gateway_backtest.py.

    ./run.sh python research/opening_range_breakout_v1/run.py            # all roots, A & B
    ./run.sh python research/opening_range_breakout_v1/run.py MNQ        # one root

Reports, per root x version: the setup funnel (auditable: sessions->setups->breakouts->fills),
exit-reason liveness (is the trail actually firing?), net $/contract under three cost scenarios,
long/short split, per-quarter net, and a chronological 60/40 out-of-sample split.
"""
import os, sys, glob, datetime
from collections import defaultdict

STUDY = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(STUDY, "..", ".."))
FADE = os.path.join(REPO_ROOT, "research", "opening_range_fade_v1")
sys.path.insert(0, FADE)          # so `import data`/`import config` resolve to the fade study
sys.path.insert(0, STUDY)
import data as FD                  # noqa: E402  load_intraday(sym) from the shared cache
import orb                         # noqa: E402

CACHE = FD.C.PRIMARY_CACHE_DIR
EARLIEST = "2024-07-01"
ROLL_BUFFER_DAYS = 8
MONTH_CODE = {"H": 3, "M": 6, "U": 9, "Z": 12}     # quarterly cycle
YEAR_BASE = 2020

ROOT_MULT = {"MNQ": 2.0, "MES": 5.0, "M2K": 5.0}   # $ per index point
TICK_PTS  = {"MNQ": 0.25, "MES": 0.25, "M2K": 0.10}

# --- cost model (documented, printed in the report) ---
# commission round-trip, $/contract (IBKR micro, ~$0.62/side incl fees), from the fade study.
COMMISSION_RT = {"cheap": 1.24, "central": 1.24, "conservative": 1.50}
# spread crossed, in TICKS round-trip, by version. A crosses the spread on BOTH legs (market
# entry at the breakout close + market/stop exit); B enters on a resting LIMIT (no spread) and
# only crosses on the stop/market exit.
SPREAD_TICKS = {"A": {"cheap": 0.0, "central": 1.5, "conservative": 3.0},
                "B": {"cheap": 0.0, "central": 0.75, "conservative": 2.0}}


def third_friday(y, m):
    d = datetime.date(y, m, 1)
    return datetime.date(y, m, 1 + (4 - d.weekday()) % 7 + 14)


def contract_windows(root):
    """Offline [(localSymbol, start_iso, end_iso_exclusive)] front-month windows from the cache."""
    codes = set()
    for p in glob.glob(os.path.join(CACHE, f"{root}[HMUZ][0-9]_2*.json")):
        codes.add(os.path.basename(p).split("_")[0])          # e.g. MNQU4
    rolls = []
    for code in codes:
        letter, digit = code[len(root)], code[len(root) + 1]
        y = YEAR_BASE + int(digit)
        exp = third_friday(y, MONTH_CODE[letter])
        rolls.append((code, exp, exp - datetime.timedelta(days=ROLL_BUFFER_DAYS)))
    rolls.sort(key=lambda r: r[1])
    floor = datetime.date.fromisoformat(EARLIEST)
    today = datetime.date.today()
    out = []
    for i, (code, _exp, roll) in enumerate(rolls):
        start = rolls[i - 1][2] if i > 0 else roll - datetime.timedelta(days=100)
        end = roll
        if end <= floor or start >= today:
            continue
        start = max(start, floor)
        end = min(end, today + datetime.timedelta(days=1))
        out.append((code, start.isoformat(), end.isoformat()))
    return out


def collect_trades(root, version):
    """Roll-stitched per-trade records. Returns (records, funnel). record=(day,q,pnl_pts,reason,side)."""
    recs = []
    f = defaultdict(int)
    for code, start, end in contract_windows(root):
        by_day = FD.load_intraday(code)
        for day, bars in by_day.items():
            if not (start <= day < end):
                continue
            f["sessions"] += 1
            s = orb.build_setup(bars)
            if s is None:
                continue
            f["setups"] += 1
            outcome, pnl, reason, side = orb.simulate(s, version)
            if outcome == "NEVER_FILLED":
                if side:
                    f["breakout_no_fill"] += 1        # broke out but (B) never retested
                else:
                    f["no_breakout"] += 1
                continue
            if outcome == "NO_ATR":
                f["no_atr"] += 1
                continue
            f["fills"] += 1
            q = f"{day[:4]}Q{(int(day[5:7]) - 1) // 3 + 1}"
            recs.append((day, q, pnl, reason, side))
    return recs, f


def econ(recs, root, version, scen):
    mult = ROOT_MULT[root]
    tick_d = TICK_PTS[root] * mult
    rt = COMMISSION_RT[scen] + SPREAD_TICKS[version][scen] * tick_d
    net = sum(p * mult - rt for (_d, _q, p, _r, _s) in recs)
    return rt, net


def report(root, version, recs, f):
    n = len(recs)
    print(f"\n==== {root}  Version {version}  (real roll-stitched 1-min) ====")
    print(f"  funnel: sessions={f['sessions']}  valid-setups={f['setups']}  "
          f"no-breakout={f['no_breakout']}  broke-out-no-fill={f['breakout_no_fill']}  "
          f"no-ATR={f['no_atr']}  FILLS={n}")
    if not n:
        print("  no fills."); return
    W = sum(1 for r in recs if r[2] > 0)
    trail = sum(1 for r in recs if r[3] == "TRAIL")
    longs = [r for r in recs if r[4] == "LONG"]
    days = sorted({r[0] for r in recs})
    print(f"  win%={100*W/n:.1f}   exit: TRAIL={trail} ({100*trail/n:.0f}%)  "
          f"TIMEOUT={n-trail} ({100*(n-trail)/n:.0f}%)   long/short={len(longs)}/{n-len(longs)}")
    print(f"  span {days[0]}..{days[-1]}  ({len(days)} trade-days, {n/len(days):.2f} fills/day)")
    for scen in ("cheap", "central", "conservative"):
        rt, net = econ(recs, root, version, scen)
        print(f"    {scen:13} rt=${rt:.2f}  net=${net:+9.0f}/contract  exp=${net/n:+7.2f}/trade")
    # long vs short at central cost
    for label, sub in (("LONG", longs), ("SHORT", [r for r in recs if r[4] == "SHORT"])):
        if sub:
            _, net = econ(sub, root, version, "central")
            w = sum(1 for r in sub if r[2] > 0)
            print(f"    {label:5} only: {len(sub):3} fills  win {100*w/len(sub):4.0f}%  "
                  f"net ${net:+8.0f}  exp ${net/len(sub):+6.2f}")
    # per-quarter (central)
    byq = defaultdict(list)
    for r in recs:
        byq[r[1]].append(r)
    print("    per-quarter (central):", end="")
    for q in sorted(byq):
        _, net = econ(byq[q], root, version, "central")
        print(f"  {q}:{net:+.0f}", end="")
    print()
    # chronological 60/40 split (central)
    split = days[int(len(days) * 0.6)]
    early = [r for r in recs if r[0] < split]
    late = [r for r in recs if r[0] >= split]
    for lab, sub in (("first60%", early), ("last40%(OOS)", late)):
        _, net = econ(sub, root, version, "central")
        w = sum(1 for r in sub if r[2] > 0) if sub else 0
        print(f"    {lab:13}: {len(sub):3} fills  win {100*w/len(sub) if sub else 0:4.0f}%  "
              f"net ${net:+8.0f}  exp ${net/len(sub) if sub else 0:+6.2f}")


def main(roots):
    print("Opening-range BREAKOUT -- Stage 1 (real micro-futures, offline from fade cache)")
    print(f"OR = first 5-min bar (09:30-09:34); trade 09:35-11:00; chandelier k={orb.K}, "
          f"intraday 1-min ATR({orb.ATR_WIN}); exit on trail or 11:00 close.")
    print("Costs: A crosses spread on both legs (market entry+exit); B enters on limit (exit only).")
    for root in roots:
        for version in ("A", "B"):
            recs, f = collect_trades(root, version)
            report(root, version, recs, f)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(args or ["MNQ", "MES", "M2K"])
