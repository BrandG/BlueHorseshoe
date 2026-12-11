"""Decompose Gordon baseline top-10 damage into selection vs bracket geometry.

Method: keep the published names/ranks fixed, then rescore each signal twice:
with its actual target/stop and with its batch's median stop percent and RR.

Run:
  .venv/bin/python research/gordon_benchmark_v1/geometry_vs_selection.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "research" / "ewf_call_scoring_v1"))

from scoring import forward_trading_days, ref_bar_equity, walk_bracket, window_end  # noqa: E402

DUCK = REPO / "data" / "ohlcv.duckdb"
MIN_BATCH_SIGNALS = 40
WINDOW_TD = 30


def load_signals() -> pd.DataFrame:
    from pymongo import MongoClient

    cols = {
        "_id": 0,
        "batch_date": 1,
        "symbol": 1,
        "strategy": 1,
        "rank": 1,
        "entry_price": 1,
        "stop_loss": 1,
        "take_profit_t1": 1,
    }
    client = MongoClient(
        os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"),
        serverSelectionTimeoutMS=15000,
    )
    try:
        db = client[os.environ.get("MONGO_DB", "bluehorseshoe")]
        df = pd.DataFrame(list(db.journal_signals.find({"strategy": "baseline"}, cols)))
    finally:
        client.close()

    if df.empty:
        return df
    for col in ("rank", "entry_price", "stop_loss", "take_profit_t1"):
        df[col] = pd.to_numeric(df.get(col), errors="coerce")
    df["batch_date"] = pd.to_datetime(df["batch_date"], errors="coerce")
    df = df[(df["strategy"] == "baseline") & (df["batch_date"].dt.year == 2026)]
    return df.dropna(subset=["batch_date", "symbol", "rank", "stop_loss", "take_profit_t1"])


def load_symbol_bars(con: duckdb.DuckDBPyConnection, symbol: str) -> dict[str, np.ndarray] | None:
    q = con.execute(
        """
        select date as ts, open, high, low, close
        from ohlcv
        where symbol = ?
        order by date
        """,
        [symbol],
    ).df()
    if len(q) < WINDOW_TD:
        return None
    ts = pd.to_datetime(q["ts"], errors="coerce").to_numpy(dtype="datetime64[ns]")
    ok = ~pd.isna(ts)
    if not np.all(ok):
        q = q.loc[ok].copy()
        ts = ts[ok]
    if len(q) < WINDOW_TD:
        return None
    return {
        "ts": ts,
        "open": q["open"].to_numpy(float),
        "high": q["high"].to_numpy(float),
        "low": q["low"].to_numpy(float),
        "close": q["close"].to_numpy(float),
        "date": ts.astype("datetime64[D]"),
    }


def score_actual(df: pd.DataFrame) -> pd.DataFrame:
    con = duckdb.connect(str(DUCK), read_only=True)
    rows: list[dict[str, object]] = []
    try:
        for symbol, sub in df.groupby("symbol", sort=True):
            bars = load_symbol_bars(con, str(symbol))
            if bars is None:
                continue
            for r in sub.itertuples(index=False):
                target = float(r.take_profit_t1)
                stop = float(r.stop_loss)
                if not (np.isfinite(target) and np.isfinite(stop)):
                    continue
                i0 = ref_bar_equity(bars, pd.Timestamp(r.batch_date) + pd.Timedelta(hours=23))
                if i0 is None or forward_trading_days(bars, i0) < WINDOW_TD:
                    continue
                ref = float(bars["open"][i0])
                if not np.isfinite(ref) or target <= ref or stop >= ref:
                    continue
                risk = ref - stop
                # SPEC 2 degenerate-bracket gate: a stop within 0.1% of the reference
                # makes R = move/risk explode (R in the thousands), which wrecks the mean
                # and inflates SE ~5x. scoring.py enforces this; without it the actual-
                # geometry leg is not comparable to the earlier rank-vs-random result.
                if risk <= 0 or risk < 0.001 * ref:
                    continue
                iw = window_end(bars, i0, WINDOW_TD)
                actual = walk_bracket(bars, i0, iw, ref, target, stop, side=1)["R"]
                rows.append(
                    {
                        "batch_date": pd.Timestamp(r.batch_date).normalize(),
                        "symbol": symbol,
                        "rank": float(r.rank),
                        "ref": ref,
                        "stop_pct": risk / ref,
                        "rr": (target - ref) / risk,
                        "R_actual": actual,
                        "i0": i0,
                        "iw": iw,
                    }
                )
            del bars
    finally:
        con.close()
    return pd.DataFrame(rows)


def add_pool_geometry_scores(scored: pd.DataFrame) -> pd.DataFrame:
    if scored.empty:
        return scored

    med = (
        scored.replace([np.inf, -np.inf], np.nan)
        .dropna(subset=["stop_pct", "rr"])
        .groupby("batch_date")
        .agg(median_stop_pct=("stop_pct", "median"), median_rr=("rr", "median"))
    )
    con = duckdb.connect(str(DUCK), read_only=True)
    rows: list[dict[str, object]] = []
    try:
        for symbol, sub in scored.groupby("symbol", sort=True):
            bars = load_symbol_bars(con, str(symbol))
            if bars is None:
                continue
            for r in sub.itertuples(index=False):
                if r.batch_date not in med.index:
                    continue
                median_stop_pct = float(med.loc[r.batch_date, "median_stop_pct"])
                median_rr = float(med.loc[r.batch_date, "median_rr"])
                if not (np.isfinite(median_stop_pct) and np.isfinite(median_rr)):
                    continue
                if median_stop_pct <= 0 or median_rr <= 0:
                    continue
                ref = float(r.ref)
                stop = ref * (1.0 - median_stop_pct)
                target = ref * (1.0 + median_rr * median_stop_pct)
                pool = walk_bracket(bars, int(r.i0), int(r.iw), ref, target, stop, side=1)["R"]
                rows.append(
                    {
                        "batch_date": r.batch_date,
                        "symbol": r.symbol,
                        "rank": r.rank,
                        "R_actual": r.R_actual,
                        "R_pool": pool,
                    }
                )
            del bars
    finally:
        con.close()
    return pd.DataFrame(rows)


def batch_effects(scored: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for batch_date, sub in scored.groupby("batch_date", sort=True):
        sub = sub.dropna(subset=["rank", "R_actual", "R_pool"]).sort_values("rank")
        if len(sub) < MIN_BATCH_SIGNALS:
            continue
        top = sub.head(10)
        rows.append(
            {
                "batch_date": batch_date,
                "n_signals": len(sub),
                "A": float(top["R_actual"].mean()),
                "B": float(top["R_pool"].mean()),
                "C": float(sub["R_actual"].mean()),
                "D": float(sub["R_pool"].mean()),
            }
        )
    batches = pd.DataFrame(rows)
    if batches.empty:
        return batches
    batches["d_actual"] = batches["A"] - batches["C"]
    batches["d_neutral"] = batches["B"] - batches["D"]
    batches["geometry_effect"] = batches["d_actual"] - batches["d_neutral"]
    return batches


def metric(values: pd.Series) -> tuple[float, float, float, float]:
    x = values.to_numpy(float)
    mean = float(np.mean(x))
    se = float(np.std(x, ddof=1) / np.sqrt(len(x))) if len(x) > 1 else np.nan
    lo = mean - 1.96 * se if np.isfinite(se) else np.nan
    hi = mean + 1.96 * se if np.isfinite(se) else np.nan
    return mean, se, lo, hi


def fmt(value: float, spec: str = "+.4f") -> str:
    return "nan" if not np.isfinite(value) else format(value, spec)


def markdown_table(rows: list[dict[str, object]]) -> str:
    headers = list(rows[0])
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(row[h]) for h in headers) + " |")
    return "\n".join(lines)


def interpretation(d_actual: float, d_neutral: float, geometry_effect: float) -> str:
    total = abs(d_actual)
    if total == 0 or not np.isfinite(total):
        return "INTERPRETATION: no measurable top-10 damage to decompose."
    selection_pct = 100.0 * abs(d_neutral) / total
    geometry_pct = 100.0 * abs(geometry_effect) / total
    if abs(d_neutral) <= 0.25 * total:
        driver = "damage is mostly GEOMETRY (bad target/stop placement)"
    elif abs(d_neutral - d_actual) <= 0.25 * total:
        driver = "damage is mostly SELECTION (bad names)"
    else:
        driver = "both selection and geometry contribute"
    return (
        "INTERPRETATION: "
        f"{driver}; split approx selection {selection_pct:.0f}% / geometry {geometry_pct:.0f}%."
    )


def main() -> None:
    raw = load_signals()
    if raw.empty:
        print("No baseline journal_signals found for batch_date year 2026.")
        return

    actual = score_actual(raw)
    scored = add_pool_geometry_scores(actual)
    batches = batch_effects(scored)
    if batches.empty:
        print("No batches with >=40 valid signals after scoring.")
        return

    rows = []
    for name in ("d_actual", "d_neutral", "geometry_effect"):
        mean, se, lo, hi = metric(batches[name])
        rows.append(
            {
                "metric": name,
                "mean_R": fmt(mean),
                "SE": fmt(se, ".4f"),
                "CI95": f"[{fmt(lo)}, {fmt(hi)}]",
            }
        )

    d_actual = float(batches["d_actual"].mean())
    d_neutral = float(batches["d_neutral"].mean())
    geometry_effect = float(batches["geometry_effect"].mean())
    print(
        f"Signals: raw={len(raw):,}, scored={len(scored):,}; "
        f"batches={len(batches)} (>= {MIN_BATCH_SIGNALS} signals)"
    )
    print(markdown_table(rows))
    print(interpretation(d_actual, d_neutral, geometry_effect))


if __name__ == "__main__":
    main()
