"""Score GORDON's own published picks on the IDENTICAL yardstick used for the vendors.

Why this exists
---------------
research/ewf_call_scoring_v1 and ewi_call_scoring_v1 measured two Elliott Wave vendors with
a pre-committed bracketed-R rule. Those numbers float without a reference point: is EWF's
+0.016R bad? Compared to what? Gordon's published ideas carry entry, stop and target on
every row, so the same rule can be applied directly — same window, same nulls, same canary.

THIS IS NOT A REPLACEMENT FOR THE BACKTEST. Gordon's own backtester models limit fills,
trailing stops, hold-day caps and position sizing. This deliberately throws all of that
away and applies the vendor rule verbatim, because the only question here is
"on one identical yardstick, how does my system compare to the thing I'd pay for?"

Primary read (vendor rule): reference = next daily OPEN after the pick date; the stated
limit price is ignored, exactly as a vendor's stated levels are measured from the first
tradeable price after publication.
Sensitivity (Gordon's own terms): limit fill at entry_price if touched within the window.

Run:  ./run_research.sh python research/gordon_benchmark_v1/score_gordon.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "research"))
sys.path.insert(0, str(REPO / "research" / "ewf_call_scoring_v1"))

from _lib import clustered_se, newey_west_se  # noqa: E402
import scoring  # noqa: E402  (the EWF study's engine — identical rule)
from price_sources import PriceLib  # noqa: E402

OUT = HERE / "data" / "gordon_scored.parquet"


def load_ideas() -> pd.DataFrame:
    from pymongo import MongoClient
    c = MongoClient(os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"),
                    serverSelectionTimeoutMS=10000)
    db = c[os.environ.get("MONGO_DB", "bluehorseshoe")]
    df = pd.DataFrame(list(db.trade_ideas.find({}, {"_id": 0})))
    c.close()
    for col in ("entry_price", "stop_loss", "take_profit_t1"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["date"] = pd.to_datetime(df["batch_date"])
    return df


def score(df: pd.DataFrame, lib: PriceLib) -> pd.DataFrame:
    rows = []
    for _, r in df.iterrows():
        row = {"batch_date": r.date, "symbol": r.symbol, "strategy": r.strategy,
               "rank": r.get("rank"), "stage": None}
        rows.append(row)

        tgt, stop, limit = r.take_profit_t1, r.stop_loss, r.entry_price
        if not (np.isfinite(tgt) and np.isfinite(stop) and np.isfinite(limit)):
            row["stage"] = "no-levels"
            continue
        # direction from geometry (Gordon equities are long-only; assert rather than assume)
        side = 1 if tgt > stop else -1
        row["side"] = side

        bars = lib.equity_bars(r.symbol)
        if bars is None:
            row["stage"] = "no-price-data"
            continue
        # picks are published after the close of batch_date -> reference is the NEXT open
        i0 = scoring.ref_bar_equity(bars, pd.Timestamp(r.date) + pd.Timedelta(hours=23))
        if i0 is None or i0 == 0:
            row["stage"] = "no-price-data"
            continue
        if scoring.forward_trading_days(bars, i0) < 30:
            row["stage"] = "insufficient-forward-data"
            continue

        ref = float(bars["open"][i0])
        if side * (tgt - ref) <= 0 or side * (ref - stop) <= 0:
            row["stage"] = "levels-inconsistent"
            continue
        if abs(stop - ref) < 0.001 * ref:
            row["stage"] = "levels-inconsistent"
            continue

        row["stage"] = "scored"
        row["ref"] = ref
        for w in scoring.WINDOWS_TD:
            iw = scoring.window_end(bars, i0, w)
            res = scoring.walk_bracket(bars, i0, iw, ref, tgt, stop, side)
            row[f"outcome_{w}"] = res["outcome"]
            row[f"R_{w}"] = res["R"]
            row[f"R_{w}_drop_ambig"] = res["R_drop_ambiguous"]
        row["ref_ts"] = pd.Timestamp(bars["ts"][i0])

        # nulls: identical geometry, direction replaced (SPEC 4)
        tdist, idist = abs(tgt - ref), abs(stop - ref)
        trend = scoring.trend_direction(bars, i0)
        rand = scoring.random_direction(abs(hash((r.symbol, str(r.date)))) % (2**31))
        row["R_null_trend"] = (scoring.null_type_a(bars, i0, ref, trend, tdist, idist)
                               if trend else np.nan)
        row["R_null_random"] = scoring.null_type_a(bars, i0, ref, rand, tdist, idist)

        # sensitivity: Gordon's own limit-fill mechanics
        iw = scoring.window_end(bars, i0, 30)
        fill = next((i for i in range(i0, iw + 1)
                     if bars["low"][i] <= limit <= bars["high"][i]), None)
        if fill is not None and side * (tgt - limit) > 0 and side * (limit - stop) > 0:
            row["R_30_limitfill"] = scoring.walk_bracket(
                bars, fill, iw, limit, tgt, stop, side)["R"]
        else:
            row["R_30_limitfill"] = np.nan
            row["limit_no_fill"] = fill is None
    return pd.DataFrame(rows)


def block(sub: pd.DataFrame, label: str) -> None:
    r = sub["R_30"].to_numpy(float)
    ok = ~np.isnan(r)
    r, sub = r[ok], sub[ok]
    if len(r) < 5:
        print(f"\n[{label}] n={len(r)} — too few to report")
        return
    order = np.argsort(sub["ref_ts"].to_numpy())
    nw = newey_west_se(r[order], L=29)
    cse = clustered_se(r, sub["symbol"].to_numpy())
    amb = int((sub["outcome_30"] == "ambiguous").sum())
    print(f"\n[{label}] n={len(r)}  mean R={r.mean():+.4f}  total R={r.sum():+.1f}  "
          f"NW-SE={nw:.4f}  clust-SE={cse:.4f}")
    print(f"  CI95(NW) = [{r.mean()-1.96*nw:+.4f}, {r.mean()+1.96*nw:+.4f}]  "
          f"hit rate={(sub['outcome_30']=='win').mean():.1%}  ambiguous={amb} "
          f"(drop-ambig mean R={np.nanmean(sub['R_30_drop_ambig']):+.4f})")
    for null in ("R_null_trend", "R_null_random"):
        n = sub[null].to_numpy(float)
        pair = ~np.isnan(n)
        if pair.sum() > 3:
            d = r[pair] - n[pair]
            se = d.std(ddof=1) / np.sqrt(len(d))
            print(f"  paired dR vs {null[7:]:6s}: {d.mean():+.4f} (SE {se:.4f}, n={len(d)})"
                  f"   [null own mean R={n[pair].mean():+.4f}]")
    rnd = sub["R_null_random"].to_numpy(float)
    rnd = rnd[~np.isnan(rnd)]
    if len(rnd) > 30:
        se = rnd.std(ddof=1) / np.sqrt(len(rnd))
        flag = "OK" if abs(rnd.mean()) < 2 * se else "*** NON-NEUTRAL ***"
        print(f"  canary: random-null mean R={rnd.mean():+.4f} (SE {se:.4f}) -> {flag}")
    for w in (10, 60):
        print(f"  window {w}td: mean R={np.nanmean(sub[f'R_{w}']):+.4f}")
    lf = sub["R_30_limitfill"].to_numpy(float)
    lf = lf[~np.isnan(lf)]
    if len(lf) > 5:
        print(f"  sensitivity (limit fill at entry_price): n={len(lf)} mean R={lf.mean():+.4f}")


def main() -> None:
    df = load_ideas()
    print(f"loaded {len(df)} published ideas, {df.batch_date.nunique()} batch dates "
          f"({df.batch_date.min()} .. {df.batch_date.max()})")
    lib = PriceLib()
    try:
        s = score(df, lib)
    finally:
        lib.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    s.to_parquet(OUT, index=False)

    print("\n" + "=" * 74)
    print("FUNNEL (every published idea)")
    print(s["stage"].value_counts().to_string())
    print(f"\ngradeable rate: {(s.stage=='scored').mean():.1%}  "
          f"(vendor comparison: EWF 30.1%, EWI 0.0%)")
    sc = s[s.stage == "scored"].copy()
    block(sc, "GORDON — all published ideas")
    for strat, sub in sc.groupby("strategy"):
        if len(sub) >= 30:
            block(sub, f"GORDON — {strat}")
    sc["year"] = sc.batch_date.dt.year
    yr = sc.groupby("year")["R_30"].agg(["count", "mean"])
    print("\nper-year mean R: " + "  ".join(f"{y}:{m:+.3f}({int(c)})"
                                            for y, (c, m) in yr.iterrows()))


if __name__ == "__main__":
    main()
