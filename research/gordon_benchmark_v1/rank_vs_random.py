"""Paired batch-level top/bottom rank comparison against random selection."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data" / "selection_edge.parquet"


def ci95(mean: float, se: float) -> str:
    if np.isnan(se):
        return "[nan, nan]"
    return f"[{mean - 1.96 * se:+.4f}, {mean + 1.96 * se:+.4f}]"


def stats(values: pd.Series) -> tuple[float, float, str]:
    d = values.to_numpy(float)
    if len(d) == 0:
        return np.nan, np.nan, "[nan, nan]"
    mean = float(np.mean(d))
    se = float(np.std(d, ddof=1) / np.sqrt(len(d))) if len(d) > 1 else np.nan
    return mean, se, ci95(mean, se)


def fmt(value: float, spec: str) -> str:
    return "nan" if np.isnan(value) else format(value, spec)


def summarize(label: str, batches: pd.DataFrame) -> dict[str, object]:
    top_mean, top_se, top_ci = stats(batches["d_top"])
    bot_mean, bot_se, bot_ci = stats(batches["d_bot"])
    return {
        "split": label,
        "n_batches": len(batches),
        "mean d_top": fmt(top_mean, "+.4f"),
        "SE top": fmt(top_se, ".4f"),
        "CI95 top": top_ci,
        "mean d_bot": fmt(bot_mean, "+.4f"),
        "SE bot": fmt(bot_se, ".4f"),
        "CI95 bot": bot_ci,
    }


def markdown_table(rows: list[dict[str, object]]) -> str:
    headers = list(rows[0])
    out = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        out.append("| " + " | ".join(str(row[h]) for h in headers) + " |")
    return "\n".join(out)


def batch_row(batch_date: pd.Timestamp, sub: pd.DataFrame) -> dict[str, object]:
    ranked = sub.sort_values("rank", ascending=True)
    top10 = ranked.head(10)["R_30"].mean()
    bot10 = ranked.tail(10)["R_30"].mean()
    rand = sub["R_30"].mean()
    return {
        "batch_date": batch_date,
        "year": batch_date.year,
        "n_signals": len(sub),
        "d_top": top10 - rand,
        "d_bot": bot10 - rand,
    }


def median_halves(batches_2026: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    median_date = batches_2026["batch_date"].median()
    return (
        batches_2026[batches_2026["batch_date"] <= median_date],
        batches_2026[batches_2026["batch_date"] > median_date],
    )


def main() -> None:
    df = pd.read_parquet(DATA)
    df = df[df["strategy"] == "baseline"].copy()
    df["batch_date"] = pd.to_datetime(df["batch_date"])
    df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
    df["R_30"] = pd.to_numeric(df["R_30"], errors="coerce")
    df = df.dropna(subset=["batch_date", "rank", "R_30"])

    grouped = list(df.groupby("batch_date", sort=True))
    used = [(dt, sub) for dt, sub in grouped if len(sub) >= 40]
    skipped = len(grouped) - len(used)
    batches = pd.DataFrame(batch_row(dt, sub) for dt, sub in used)

    rows = [summarize("All", batches)]
    for year in (2022, 2026):
        rows.append(summarize(str(year), batches[batches["year"] == year]))
    h1, h2 = median_halves(batches[batches["year"] == 2026])
    rows.append(summarize("2026 H1", h1))
    rows.append(summarize("2026 H2", h2))

    top_mean, top_se, top_ci = stats(batches["d_top"])
    sig = abs(top_mean) > 1.96 * top_se if not np.isnan(top_se) else False
    verdict = "beats" if top_mean > 0 else "loses to" if top_mean < 0 else "matches"

    print(f"Batches used: {len(batches)}; skipped (<40 signals): {skipped}")
    print(markdown_table(rows))
    print(
        f"Top-10 {verdict} random on mean d_top ({fmt(top_mean, '+.4f')}, "
        f"SE {fmt(top_se, '.4f')}, CI95 {top_ci}); "
        f"{'statistically significant' if sig else 'not statistically significant'} at 95%."
    )


if __name__ == "__main__":
    main()
