"""Does GORDON's ranker actually rank? Selection-edge test on the full signal journal.

The question
------------
Every `-p` run scores the universe and emits a ranked list (rank 1 = best). The whole
scorer rests on the assumption that rank predicts outcome. CLAUDE.md records that the `-o`
weight optimizer was RETIRED 2026-06-11 because "the additive scorer has no validated
selection edge" — this measures that claim directly instead of assuming it, on 189,668
signals across 140 batch dates (ranks 1..2031) rather than the n=58 available from
trade_ideas.

Three rankers are tested, each on the same bracketed-R outcome:
  1. rank            (the published ordering)
  2. composite_score (what produces the rank)
  3. ml_win_probability (the ML overlay's stated win probability)

Method: identical to the vendor rule (research/ewf_call_scoring_v1) so numbers stay
comparable — reference = next daily open, target = take_profit_t1, stop = stop_loss,
30 trading days, ambiguous scored -1R.

Statistics: signals within one batch_date share that day's market move, so that is the
dominant correlation — SEs are CLUSTERED BY BATCH DATE, not by symbol. A naive iid SE on
190k rows would be wildly overconfident.

Memory: bars are loaded one symbol at a time and discarded, so peak RSS stays flat
regardless of universe size. Run through run_research.sh.

Run:  ./run_research.sh python research/gordon_benchmark_v1/selection_edge.py
      ./run_research.sh python research/gordon_benchmark_v1/selection_edge.py --limit-symbols 200
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "research" / "ewf_call_scoring_v1"))
import scoring  # noqa: E402

OUT = HERE / "data" / "selection_edge.parquet"
DUCK = REPO / "data" / "ohlcv.duckdb"


def load_signals() -> pd.DataFrame:
    from pymongo import MongoClient
    c = MongoClient(os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"),
                    serverSelectionTimeoutMS=15000)
    db = c[os.environ.get("MONGO_DB", "bluehorseshoe")]
    cols = {"_id": 0, "batch_date": 1, "symbol": 1, "strategy": 1, "rank": 1,
            "composite_score": 1, "ml_win_probability": 1, "entry_price": 1,
            "stop_loss": 1, "take_profit_t1": 1}
    df = pd.DataFrame(list(db.journal_signals.find({}, cols)))
    c.close()
    for k in ("entry_price", "stop_loss", "take_profit_t1", "composite_score",
              "ml_win_probability", "rank"):
        df[k] = pd.to_numeric(df.get(k), errors="coerce")
    df["date"] = pd.to_datetime(df["batch_date"])
    return df


def score_all(df: pd.DataFrame, limit_symbols: int | None) -> pd.DataFrame:
    con = duckdb.connect(str(DUCK), read_only=True)
    syms = sorted(df.symbol.dropna().unique())
    if limit_symbols:
        syms = syms[:limit_symbols]
    out = []
    for n, sym in enumerate(syms, 1):
        q = con.execute("select date as ts, open, high, low, close from ohlcv "
                        "where symbol = ? order by date", [sym]).df()
        if len(q) < 60:
            continue
        ts = pd.to_datetime(q["ts"]).values.astype("datetime64[ns]")
        bars = {"ts": ts, "open": q["open"].to_numpy(float), "high": q["high"].to_numpy(float),
                "low": q["low"].to_numpy(float), "close": q["close"].to_numpy(float),
                "date": ts.astype("datetime64[D]")}
        for r in df[df.symbol == sym].itertuples():
            tgt, stop = r.take_profit_t1, r.stop_loss
            if not (np.isfinite(tgt) and np.isfinite(stop)):
                continue
            side = 1 if tgt > stop else -1
            i0 = scoring.ref_bar_equity(bars, pd.Timestamp(r.date) + pd.Timedelta(hours=23))
            if i0 is None or i0 == 0:
                continue
            if scoring.forward_trading_days(bars, i0) < 30:
                continue
            ref = float(bars["open"][i0])
            if side * (tgt - ref) <= 0 or side * (ref - stop) <= 0:
                continue
            if abs(stop - ref) < 0.001 * ref:
                continue
            iw = scoring.window_end(bars, i0, 30)
            res = scoring.walk_bracket(bars, i0, iw, ref, tgt, stop, side)
            rand = scoring.random_direction(abs(hash((sym, str(r.date)))) % (2**31))
            out.append({
                "batch_date": r.date, "symbol": sym, "strategy": r.strategy,
                "rank": r.rank, "composite_score": r.composite_score,
                "ml_win_probability": r.ml_win_probability,
                "R_30": res["R"], "outcome": res["outcome"],
                "R_null_random": scoring.null_type_a(
                    bars, i0, ref, rand, abs(tgt - ref), abs(stop - ref)),
            })
        del bars, q
        if n % 250 == 0:
            print(f"  {n}/{len(syms)} symbols, {len(out)} scored", flush=True)
    con.close()
    return pd.DataFrame(out)


def cluster_se(r: np.ndarray, groups: np.ndarray) -> float:
    """SE clustered on `groups` (batch date). Same-day signals move together."""
    df = pd.DataFrame({"r": r, "g": groups})
    m = df.r.mean()
    gsum = df.groupby("g").r.apply(lambda s: (s - m).sum())
    n = len(df)
    return float(np.sqrt((gsum ** 2).sum()) / n)


def decile_table(d: pd.DataFrame, col: str, label: str, ascending: bool) -> None:
    """Bucket by `col` WITHIN each batch (ranks are per-batch), then mean R per bucket."""
    x = d.dropna(subset=[col]).copy()
    if len(x) < 500:
        print(f"\n[{label}] too few rows ({len(x)})")
        return
    x["bucket"] = (x.groupby("batch_date")[col]
                    .transform(lambda s: pd.qcut(s.rank(method="first", ascending=ascending),
                                                 10, labels=False, duplicates="drop")))
    x = x.dropna(subset=["bucket"])
    print(f"\n[{label}]  (bucket 0 = {'best' if ascending else 'highest'} {col})")
    print(f"  {'bucket':>6} {'n':>7} {'mean R':>9} {'SE(clust)':>10} {'hit%':>7}")
    means = []
    for b, sub in x.groupby("bucket"):
        r = sub.R_30.to_numpy(float)
        se = cluster_se(r, sub.batch_date.to_numpy())
        means.append(r.mean())
        print(f"  {int(b):>6} {len(r):>7} {r.mean():>+9.4f} {se:>10.4f} "
              f"{(sub.outcome=='win').mean():>6.1%}")
    top, bot = x[x.bucket == 0], x[x.bucket == x.bucket.max()]
    rt, rb = top.R_30.to_numpy(float), bot.R_30.to_numpy(float)
    diff = rt.mean() - rb.mean()
    se_d = np.sqrt(cluster_se(rt, top.batch_date.to_numpy()) ** 2
                   + cluster_se(rb, bot.batch_date.to_numpy()) ** 2)
    from scipy.stats import spearmanr
    rho, p = spearmanr(x.bucket, x.R_30)
    print(f"  top-vs-bottom decile: {diff:+.4f}R  (SE {se_d:.4f}, "
          f"{'SIGNIFICANT' if abs(diff) > 1.96*se_d else 'not significant'})")
    print(f"  monotonicity: Spearman rho(bucket, R) = {rho:+.4f} (p={p:.3g}) "
          f"— negative means better buckets score higher")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit-symbols", type=int, default=None)
    ap.add_argument("--refresh", action="store_true",
                    help="rescore even if data/selection_edge.parquet exists")
    args = ap.parse_args()

    # The cache carries no record of how it was built, so a --limit-symbols smoke run
    # writes a PARTIAL file that a later full run would silently reuse. Refuse to reuse
    # unless the cached universe matches the DB's symbol count.
    reuse = False
    if OUT.exists() and not args.limit_symbols and not args.refresh:
        d = pd.read_parquet(OUT)
        cached_syms = d.symbol.nunique()
        print(f"found cache {OUT}: {len(d):,} signals over {cached_syms} symbols")
        reuse = cached_syms > 1000  # a smoke run covers far fewer
        if not reuse:
            print("  -> looks like a partial smoke run; rescoring in full "
                  "(pass --refresh to force)")
    if not reuse:
        df = load_signals()
        print(f"loaded {len(df):,} signals, {df.batch_date.nunique()} batch dates, "
              f"{df.symbol.nunique()} symbols")
        d = score_all(df, args.limit_symbols)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        d.to_parquet(OUT, index=False)
        print(f"wrote {OUT}: {len(d):,} scored signals")

    print("\n" + "=" * 74)
    r = d.R_30.to_numpy(float)
    se = cluster_se(r, d.batch_date.to_numpy())
    print(f"ALL SIGNALS  n={len(r):,}  mean R={r.mean():+.4f}  SE(clustered by date)={se:.4f}"
          f"  CI95=[{r.mean()-1.96*se:+.4f}, {r.mean()+1.96*se:+.4f}]")
    rn = d.R_null_random.dropna().to_numpy(float)
    sen = cluster_se(rn, d.dropna(subset=["R_null_random"]).batch_date.to_numpy())
    flag = "OK" if abs(rn.mean()) < 2 * sen else "*** NON-NEUTRAL ***"
    print(f"canary: random-null mean R={rn.mean():+.4f} (SE {sen:.4f}) -> {flag}")

    for strat, sub in d.groupby("strategy"):
        if len(sub) < 2000:
            continue
        print(f"\n{'='*74}\nSTRATEGY: {strat}  (n={len(sub):,})")
        decile_table(sub, "rank", f"{strat} — by published RANK", ascending=True)
        decile_table(sub, "composite_score", f"{strat} — by COMPOSITE SCORE", ascending=False)
        decile_table(sub, "ml_win_probability", f"{strat} — by ML WIN PROBABILITY",
                     ascending=False)


if __name__ == "__main__":
    main()
