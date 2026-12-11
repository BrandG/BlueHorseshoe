"""Draw individual opening-range-breakout trades on real stock (SPY/QQQ) 1-min bars, so the
strategy is something you can SEE rather than a table of numbers.

Each chart shows one morning (9:30-11:00): candlesticks, the first-5-min high/low band (the
"opening range"), the bar where price first closes out of that band (the breakout), the entry,
the trailing stop riding behind price, and the exit -- with the plain $/share result.

    ./run.sh python research/opening_range_breakout_v1/chart_orb.py
Writes PNGs to research/opening_range_breakout_v1/charts/ and prints the paths.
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

OUT = os.path.join(STUDY, "charts")
GREEN, RED, ORANGE, BLUE = "#1a9850", "#d73027", "#f46d43", "#4575b4"


def draw(sym, day, bars, version, t, fname):
    o = t  # trace dict (status == filled)
    ordered = orb.build_setup(bars)["ordered"]
    n = len(ordered)
    H5 = orb.build_setup(bars)["H5"]; L5 = orb.build_setup(bars)["L5"]
    fig, ax = plt.subplots(figsize=(13, 7))

    # candlesticks
    for i, (_hm, op, hi, lo, cl) in enumerate(ordered):
        up = cl >= op
        ax.plot([i, i], [lo, hi], color="#666", linewidth=0.7, zorder=1)
        ax.add_patch(Rectangle((i - 0.3, min(op, cl)), 0.6, abs(cl - op) or 0.005,
                               facecolor=(GREEN if up else RED), edgecolor="none", alpha=0.9, zorder=2))

    # opening-range band
    ax.axhspan(L5, H5, color=BLUE, alpha=0.10, zorder=0)
    ax.axhline(H5, color=BLUE, lw=1.0, ls="--", alpha=0.7)
    ax.axhline(L5, color=BLUE, lw=1.0, ls="--", alpha=0.7)
    ax.text(n * 0.995, H5, "  first-5 HIGH", va="bottom", ha="right", color=BLUE, fontsize=9)
    ax.text(n * 0.995, L5, "  first-5 LOW", va="top", ha="right", color=BLUE, fontsize=9)
    ax.axvspan(-0.5, 4.5, color="#888", alpha=0.08)
    ax.text(2, ax.get_ylim()[1], "opening\n5-min range", ha="center", va="top", fontsize=8, color="#555")

    # breakout marker
    bo = o["bo_idx"]
    ax.axvline(bo, color="#888", ls=":", lw=1)
    ax.annotate("breakout\n(1-min close out of range)", xy=(bo, ordered[bo][4]),
                xytext=(bo + 3, ordered[bo][4]), fontsize=8, color="#555",
                arrowprops=dict(arrowstyle="->", color="#888"))

    # trailing stop path (stepped)
    xs = [p[0] for p in o["path"]]; ys = [p[1] for p in o["path"]]
    ax.step(xs, ys, where="post", color=ORANGE, lw=1.6, label="trailing stop", zorder=3)

    # entry + exit
    long = o["side"] == "LONG"
    ax.scatter([o["entry_idx"]], [o["entry"]], marker="^" if long else "v", s=180,
               color=GREEN, edgecolor="k", zorder=5)
    ax.annotate(f"{'BUY' if long else 'SELL'} ${o['entry']:.2f}", xy=(o["entry_idx"], o["entry"]),
                xytext=(o["entry_idx"] - 8, o["entry"]), fontsize=9, color=GREEN, weight="bold")
    exit_lbl = "trailing stop hit" if o["reason"] == "TRAIL" else "11:00 exit"
    ax.scatter([o["exit_idx"]], [o["exit_price"]], marker="X", s=180, color=RED, edgecolor="k", zorder=5)
    ax.annotate(f"EXIT ${o['exit_price']:.2f}\n({exit_lbl})", xy=(o["exit_idx"], o["exit_price"]),
                xytext=(o["exit_idx"] + 1, o["exit_price"]), fontsize=9, color=RED, weight="bold")

    pnl = o["pnl"]
    res = f"{'WIN' if pnl > 0 else 'LOSS'}   {pnl:+.2f} $/share"
    ax.text(0.01, 0.98, res, transform=ax.transAxes, fontsize=14, weight="bold",
            va="top", ha="left", color=(GREEN if pnl > 0 else RED),
            bbox=dict(boxstyle="round", fc="white", ec=(GREEN if pnl > 0 else RED)))

    vlabel = "A (enter immediately on breakout)" if version == "A" else "B (wait for retest of the level)"
    ax.set_title(f"{sym}  {day}   —   Version {vlabel}   —   {o['side']} breakout", fontsize=12)
    ticks = list(range(0, n, 15))
    ax.set_xticks(ticks); ax.set_xticklabels([ordered[i][0][:5] for i in ticks])
    ax.set_xlabel("time (ET)"); ax.set_ylabel("price ($)")
    ax.legend(loc="lower right", fontsize=9)
    ax.margins(x=0.02)
    fig.tight_layout()
    path = os.path.join(OUT, fname)
    fig.savefig(path, dpi=110); plt.close(fig)
    return path


def pick_and_draw():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for sym in ("SPY", "QQQ"):
        by_day = FD.load_intraday(sym)
        # gather filled trades per version with pnl
        for version in ("A", "B"):
            filled = []
            for day, bars in by_day.items():
                if day < "2025-06":                 # recent-ish window
                    continue
                s = orb.build_setup(bars)
                if not s:
                    continue
                t = orb.trace(s, version)
                if t.get("status") == "filled":
                    filled.append((day, bars, t))
            if not filled:
                continue
            filled.sort(key=lambda r: r[2]["pnl"])
            picks = []
            picks.append(("loss", filled[0]))                       # worst loss
            picks.append(("win", filled[-1]))                       # best win
            for tag, (day, bars, t) in picks:
                fn = f"{sym}_{version}_{tag}_{day}.png"
                made.append(draw(sym, day, bars, version, t, fn))
    return made


if __name__ == "__main__":
    for p in pick_and_draw():
        print(p)
