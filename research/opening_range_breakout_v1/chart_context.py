"""Context-vs-outcome quadrant: four semis mornings, one per (context, outcome) cell, each with
SPY overlaid, to SHOW that RS/gap/market context does not separate runners from stallers.

Top row = context said GO (gap-aligned + strong-vs-SPY + market tailwind, ctx3=3).
Bottom row = context said NO (all three against, ctx3=0).
Left col = RAN (never retested).  Right col = STALLED.
If context worked, the left and right columns would look different in the shaded pre-breakout
region. They don't.

    ./run.sh python research/opening_range_breakout_v1/chart_context.py
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD   # noqa
import orb          # noqa

GREEN, RED, BLUE, GREY, SPYC = "#1a9850", "#d73027", "#4575b4", "#666", "#b8860b"

# (sym, day, cell-title) — chosen from runner_context_trades.csv extremes
CELLS = [
    ("AMD", "2025-06-16", "context GO -> RAN  (+519 bps)"),
    ("AMD", "2026-05-06", "context GO -> STALLED  (-220 bps; +15% gap!)"),
    ("MRVL", "2026-05-26", "context NO -> RAN  (+219 bps)"),
    ("MU", "2026-05-12", "context NO -> STALLED  (-168 bps)"),
]


def spy_path(day):
    bars = sorted(FD.load_intraday("SPY").get(day, []))
    if not bars:
        return {}
    op = bars[0][1]
    return {b[0]: (b[4] - op) / op * 100 for b in bars}   # % since open, keyed by hm


def draw(ax, sym, day, title):
    s = orb.build_setup(FD.load_intraday(sym)[day])
    o, H5, L5 = s["ordered"], s["H5"], s["L5"]
    bo, side = orb._breakout(s)
    t = orb.trace(s, "A")
    for i, (_hm, op, hi, lo, cl) in enumerate(o):
        ax.plot([i, i], [lo, hi], color=GREY, lw=0.6, zorder=1)
        ax.add_patch(Rectangle((i - 0.3, min(op, cl)), 0.6, abs(cl - op) or 0.004,
                     facecolor=(GREEN if cl >= op else RED), edgecolor="none", zorder=2))
    ax.axhspan(L5, H5, color=BLUE, alpha=0.10, zorder=0)
    ax.axhline(H5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    ax.axhline(L5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    ax.axvspan(-0.5, 4.5, color="#888", alpha=0.10)          # opening range (context window)
    ax.axvline(bo, color="#999", ls=":", lw=1)
    if t.get("status") == "filled":
        ax.scatter([t["entry_idx"]], [t["entry"]], marker="^" if side == "LONG" else "v",
                   s=110, color="k", zorder=6)
        ax.scatter([t["exit_idx"]], [t["exit_price"]], marker="x", s=90, color=RED, zorder=6)

    # SPY since-open overlay on a twin axis (the "market context")
    ax2 = ax.twinx()
    sp = spy_path(day)
    xs = [i for i, b in enumerate(o) if b[0] in sp]
    ys = [sp[o[i][0]] for i in xs]
    ax2.plot(xs, ys, color=SPYC, lw=1.6, zorder=5, label="SPY % since open")
    ax2.axhline(0, color=SPYC, lw=0.5, ls=":", alpha=0.5)
    ax2.set_ylabel("SPY % since open", color=SPYC, fontsize=8)
    ax2.tick_params(axis="y", labelcolor=SPYC, labelsize=7)

    n = len(o)
    ax.set_xticks(range(0, n, 20))
    ax.set_xticklabels([o[i][0][:5] for i in range(0, n, 20)], fontsize=7)
    ax.set_title(f"{sym} {day}  {side}\n{title}", fontsize=10)
    ax.set_ylabel("price $", fontsize=8)
    ax.tick_params(labelsize=7)


if __name__ == "__main__":
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    for ax, (sym, day, title) in zip(axes.flat, CELLS):
        draw(ax, sym, day, title)
    fig.suptitle("Semis cluster: CONTEXT (gap + RS-vs-SPY + market tailwind) does NOT separate "
                 "runners from stallers.\nGrey band = the opening-range context window. "
                 "Gold = SPY. Left col ran, right col stalled — context looks alike.", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    p = os.path.join(STUDY, "charts_retest", "CONTEXT_quadrant.png")
    fig.savefig(p, dpi=110)
    print(p)
