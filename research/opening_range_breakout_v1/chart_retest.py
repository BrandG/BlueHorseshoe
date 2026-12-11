"""Version B (RETEST) only, drawn so each step of the rule is labeled and verifiable:
  (1) breakout: first 1-min close beyond the first-5 line
  (2) confirm : first bar entirely beyond the line (low > HIGH for a long / high < LOW for a short)
  (3) enter   : price retests the line -> LIMIT fill AT the line (first-5 high/low)
Then the trailing stop and the exit. Days where price never retests are drawn as NO TRADE.

    ./run.sh python research/opening_range_breakout_v1/chart_retest.py
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STUDY = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(STUDY, "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "research", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD          # noqa: E402
import orb                 # noqa: E402

OUT = os.path.join(STUDY, "charts_retest")
GREEN, RED, ORANGE, BLUE, GREY = "#1a9850", "#d73027", "#f46d43", "#4575b4", "#666"


def _candles(ax, ordered):
    for i, (_hm, op, hi, lo, cl) in enumerate(ordered):
        ax.plot([i, i], [lo, hi], color=GREY, lw=0.7, zorder=1)
        ax.add_patch(Rectangle((i - 0.3, min(op, cl)), 0.6, abs(cl - op) or 0.004,
                     facecolor=(GREEN if cl >= op else RED), edgecolor="none", alpha=0.9, zorder=2))


def _frame(ax, ordered, H5, L5, side):
    n = len(ordered)
    ax.axhspan(L5, H5, color=BLUE, alpha=0.10, zorder=0)
    ax.axhline(H5, color=BLUE, lw=1.0, ls="--", alpha=0.7)
    ax.axhline(L5, color=BLUE, lw=1.0, ls="--", alpha=0.7)
    ax.text(n * 0.995, H5, " first-5 HIGH", va="bottom", ha="right", color=BLUE, fontsize=9)
    ax.text(n * 0.995, L5, " first-5 LOW", va="top", ha="right", color=BLUE, fontsize=9)
    ax.axvspan(-0.5, 4.5, color="#888", alpha=0.08)
    ticks = list(range(0, n, 15))
    ax.set_xticks(ticks); ax.set_xticklabels([ordered[i][0][:5] for i in ticks])
    ax.set_xlabel("time (ET)"); ax.set_ylabel("price ($)")
    ax.margins(x=0.02)


def draw(sym, day, bars, fname):
    s = orb.build_setup(bars)
    ordered, H5, L5 = s["ordered"], s["H5"], s["L5"]
    t = orb.trace(s, "B")
    side = t.get("side")
    fig, ax = plt.subplots(figsize=(13, 7))
    _candles(ax, ordered)
    _frame(ax, ordered, H5, L5, side)
    long = side == "LONG"
    line = H5 if long else L5

    rng = H5 - L5
    lo_y, hi_y = min(b[3] for b in ordered), max(b[2] for b in ordered)
    # (1) breakout = first bar ENTIRELY beyond the line (its low/high clears it)
    bo = t["bo_idx"]
    bo_edge = ordered[bo][3] if long else ordered[bo][2]        # the low (long) / high (short)
    ax.axvline(bo, color="#999", ls=":", lw=1)
    ax.scatter([bo], [bo_edge], marker="o", s=90, facecolor="none", edgecolor="#333", zorder=5, lw=1.6)
    blab = ("(1) breakout: whole bar above line\n(1-min LOW above the HIGH)" if long
            else "(1) breakout: whole bar below line\n(1-min HIGH below the LOW)")
    ax.annotate(blab, xy=(bo, bo_edge), xytext=(bo + 2, hi_y - rng * 0.35 if long else lo_y + rng * 0.15),
                fontsize=8, color="#333", arrowprops=dict(arrowstyle="->", color="#333"))

    if t.get("status") != "filled":
        ax.text(0.01, 0.98, "NO TRADE\nprice never retested the line", transform=ax.transAxes,
                fontsize=13, weight="bold", va="top", color="#555",
                bbox=dict(boxstyle="round", fc="white", ec="#999"))
        ax.set_title(f"{sym}  {day}   —   RETEST version   —   {side} setup, stood aside", fontsize=12, pad=16)
    else:
        # (3) entry AT the line
        ei = t["entry_idx"]
        ax.scatter([ei], [line], marker="^" if long else "v", s=190, color=GREEN, edgecolor="k", zorder=6)
        ax.annotate(f"(2) retest -> {'BUY' if long else 'SELL'} at {'HIGH' if long else 'LOW'} ${line:.2f}",
                    xy=(ei, line), xytext=(ei + 1.5, line + (H5 - L5) * (0.35 if long else -0.35)),
                    fontsize=9, color=GREEN, weight="bold",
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
        ax.legend(loc="lower right", fontsize=9)
        ax.set_title(f"{sym}  {day}   —   RETEST version   —   {side} breakout", fontsize=12, pad=16)

    fig.tight_layout()
    p = os.path.join(OUT, fname)
    fig.savefig(p, dpi=110); plt.close(fig)
    return p


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    days = [
        ("SPY", "2026-01-30", "01_SPY_flagged_long_fills.png"),   # your flagged day: B DOES enter, at the high
        ("SPY", "2026-02-26", "02_SPY_flagged_short_notrade.png"),# your flagged day: B stands aside (no retest)
        ("SPY", "2026-01-13", "03_SPY_short_retest_win.png"),     # clean short retest (+1.63)
        ("QQQ", "2026-01-14", "04_QQQ_short_retest_win.png"),     # clean short retest (+1.59)
    ]
    for sym, day, fn in days:
        bars = FD.load_intraday(sym).get(day)
        if bars:
            print(draw(sym, day, bars, fn))
