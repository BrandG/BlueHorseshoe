"""Opening-range Relative Volume (SSRN 'stocks in play' construct) vs breakout outcome — charts.

Reads opening_rv_trades.csv (from opening_rv.py --dump). Three panels:
  1. scatter: log-RV vs Ver A net bps, runners vs stallers, split 2025 / 2026
  2. runner rate by RV bucket, 2025 vs 2026 side by side
  3. avg Ver A net bps by RV bucket, 2025 vs 2026

    ./run.sh python research/opening_range_breakout_v1/chart_opening_rv.py
"""
import os, csv, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STUDY = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(STUDY, "opening_rv_trades.csv")
OUT = os.path.join(STUDY, "charts_retest")
BLUE, ORANGE, GREY = "#4575b4", "#e6820a", "#888"
BUCKETS = [(0, 0.7), (0.7, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 99.0)]
BLAB = ["<0.7", "0.7-1", "1-1.5", "1.5-2", "2-3", ">3"]


def load():
    rows = []
    with open(CSV) as f:
        for r in csv.DictReader(f):
            rows.append(dict(sym=r["sym"], day=r["day"], year=r["day"][:4],
                             rv=float(r["rv"]), runner=r["runner"] == "1",
                             net=float(r["netA_bps"])))
    return rows


def bucket_stats(rows, fn):
    out = []
    for lo, hi in BUCKETS:
        g = [r for r in rows if lo <= r["rv"] < hi]
        out.append(fn(g) if g else float("nan"))
    return out


def main():
    rows = load()
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))

    for col, year in enumerate(["2025", "2026"]):
        ax = axes[0][col]
        yr = [r for r in rows if r["year"] == year]
        st = [r for r in yr if not r["runner"]]
        rn = [r for r in yr if r["runner"]]
        ax.scatter([math.log10(r["rv"]) for r in st], [r["net"] for r in st],
                   s=12, color=GREY, alpha=0.45, label=f"stallers (n={len(st)})")
        ax.scatter([math.log10(r["rv"]) for r in rn], [r["net"] for r in rn],
                   s=26, color=BLUE, alpha=0.8, marker="^", label=f"RUNNERS (n={len(rn)})")
        ax.axvline(0, color=ORANGE, lw=1, ls="--", alpha=0.8)
        ax.text(0.01, -580, " RV=1 (normal opening volume)", color=ORANGE, fontsize=8)
        ax.axhline(0, color="#333", lw=0.6)
        ax.set_xlabel("log10( opening RV )   [first-5-min vol / 14-day avg]")
        ax.set_ylabel("Ver A net bps")
        ax.set_ylim(-600, 600)
        ax.set_title(f"{year}: does a high-RV open predict the runner?  ({len(yr)} breakouts)")
        ax.legend(loc="upper right", fontsize=9)

    x = range(len(BUCKETS))
    for row, (fn, lab, ttl) in enumerate([]):
        pass
    ax = axes[1][0]
    for off, (year, colr) in enumerate([("2025", BLUE), ("2026", ORANGE)]):
        yr = [r for r in rows if r["year"] == year]
        vals = bucket_stats(yr, lambda g: 100 * sum(1 for r in g if r["runner"]) / len(g))
        ns = bucket_stats(yr, len)
        ax.bar([i + off * 0.4 - 0.2 for i in x], vals, width=0.38, color=colr,
               label=year, alpha=0.9)
        for i, (v, n) in enumerate(zip(vals, ns)):
            if v == v:
                ax.text(i + off * 0.4 - 0.2, v + 0.3, f"n={n:.0f}", ha="center", fontsize=7,
                        color="#444")
    ax.set_xticks(list(x)); ax.set_xticklabels(BLAB)
    ax.set_xlabel("opening RV bucket"); ax.set_ylabel("% of breakouts that RUN (never retest)")
    ax.set_title("Runner rate by opening-RV bucket")
    ax.legend(fontsize=9)

    ax = axes[1][1]
    for off, (year, colr) in enumerate([("2025", BLUE), ("2026", ORANGE)]):
        yr = [r for r in rows if r["year"] == year]
        vals = bucket_stats(yr, lambda g: sum(r["net"] for r in g) / len(g))
        ax.bar([i + off * 0.4 - 0.2 for i in x], vals, width=0.38, color=colr,
               label=year, alpha=0.9)
    ax.axhline(0, color="#333", lw=0.8)
    ax.set_xticks(list(x)); ax.set_xticklabels(BLAB)
    ax.set_xlabel("opening RV bucket"); ax.set_ylabel("avg Ver A net bps / trade")
    ax.set_title("Ver A edge by opening-RV bucket")
    ax.legend(fontsize=9)

    fig.suptitle("Opening-range Relative Volume (first-5-min vol vs its own 14-day avg) — "
                 "42-name universe, causal, net of 3 bps", fontsize=13)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    path = os.path.join(OUT, "OPENING_RV_tell.png")
    fig.savefig(path, dpi=110)
    print(path)


if __name__ == "__main__":
    main()
