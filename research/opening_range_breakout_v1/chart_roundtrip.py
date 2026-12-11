"""Illustrate the 'late & deep retest': price breaks out (whole bar beyond the line), runs far,
then comes ALL the way back to the line much later -- and only THEN does the limit fill. Faithful
to the corrected rule; the point is to SEE how delayed/deep the fill can be.

    ./run.sh python research/opening_range_breakout_v1/chart_roundtrip.py
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD          # noqa: E402
import orb                 # noqa: E402
from chart_retest import _candles, _frame, GREEN, RED, ORANGE, OUT as _  # noqa: E402

OUT = os.path.join(STUDY, "charts_retest")


def draw_rt(sym, day, fname):
    bars = FD.load_intraday(sym)[day]
    s = orb.build_setup(bars)
    ordered, H5, L5 = s["ordered"], s["H5"], s["L5"]
    t = orb.trace(s, "B")
    side, bo, ei = t["side"], t["bo_idx"], t["entry_idx"]
    long = side == "LONG"
    line = H5 if long else L5
    rng = H5 - L5
    lo_y, hi_y = min(b[3] for b in ordered), max(b[2] for b in ordered)

    # extreme reached between breakout and fill (the far end of the round trip)
    seg = range(bo, ei + 1)
    ext_i = max(seg, key=lambda i: ordered[i][2]) if long else min(seg, key=lambda i: ordered[i][3])
    ext_p = ordered[ext_i][2] if long else ordered[ext_i][3]
    excursion = (ext_p - line) if long else (line - ext_p)
    delay = ei - bo

    fig, ax = plt.subplots(figsize=(13, 7))
    _candles(ax, ordered)
    _frame(ax, ordered, H5, L5, side)

    # (1) breakout
    bo_edge = ordered[bo][3] if long else ordered[bo][2]
    ax.axvline(bo, color="#999", ls=":", lw=1)
    ax.scatter([bo], [bo_edge], marker="o", s=90, facecolor="none", edgecolor="#333", lw=1.6, zorder=5)
    ax.annotate("(1) breakout\nwhole bar beyond line", xy=(bo, bo_edge),
                xytext=(bo + 1.5, hi_y - rng * 0.3 if long else lo_y + rng * 0.1),
                fontsize=8, color="#333", arrowprops=dict(arrowstyle="->", color="#333"))

    # the extreme + the distance it traveled past the line
    ax.scatter([ext_i], [ext_p], marker="D", s=70, color="#7b3294", zorder=5)
    ax.annotate(f"price ran ${excursion:.2f} past the line\nbefore coming back",
                xy=(ext_i, ext_p), xytext=(ext_i + 2, ext_p + (rng * 0.5 if long else -rng * 0.5)),
                fontsize=8, color="#7b3294", arrowprops=dict(arrowstyle="->", color="#7b3294"))
    ax.annotate("", xy=(ext_i, ext_p), xytext=(ext_i, line),
                arrowprops=dict(arrowstyle="<->", color="#7b3294", ls="--", lw=1))

    # (2) delayed fill at the line
    ax.scatter([ei], [line], marker="^" if long else "v", s=200, color=GREEN, edgecolor="k", zorder=6)
    ax.annotate(f"(2) retest {delay} MINUTES after the breakout →\n"
                f"{'BUY' if long else 'SELL'} at {'HIGH' if long else 'LOW'} ${line:.2f}",
                xy=(ei, line), xytext=(ei - 30, line + (rng * 1.7 if long else -rng * 1.9)),
                fontsize=9.5, color=GREEN, weight="bold",
                arrowprops=dict(arrowstyle="->", color=GREEN))

    xs = [p[0] for p in t["path"]]; ys = [p[1] for p in t["path"]]
    ax.step(xs, ys, where="post", color=ORANGE, lw=1.6, label="trailing stop", zorder=3)
    ax.scatter([t["exit_idx"]], [t["exit_price"]], marker="X", s=190, color=RED, edgecolor="k", zorder=6)
    ax.annotate(f"EXIT ${t['exit_price']:.2f}", xy=(t["exit_idx"], t["exit_price"]),
                xytext=(t["exit_idx"] + 1, t["exit_price"]), fontsize=9, color=RED, weight="bold")

    pnl = t["pnl"]
    ax.text(0.01, 0.98, f"{'WIN' if pnl > 0 else 'LOSS'}   {pnl:+.2f} $/share",
            transform=ax.transAxes, fontsize=14, weight="bold", va="top",
            color=(GREEN if pnl > 0 else RED),
            bbox=dict(boxstyle="round", fc="white", ec=(GREEN if pnl > 0 else RED)))
    ax.set_title(f"{sym}  {day}   —   late & deep retest   —   {side}", fontsize=12, pad=16)
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    p = os.path.join(OUT, fname)
    fig.savefig(p, dpi=110); plt.close(fig)
    return p


if __name__ == "__main__":
    print(draw_rt("SPY", "2026-06-25", "RT_SPY_short_deep_retest.png"))
    print(draw_rt("QQQ", "2025-09-02", "RT_QQQ_long_deep_retest.png"))
