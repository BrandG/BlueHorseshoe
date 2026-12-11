"""Runners vs stallers, side by side, to LOOK for a visible 'tell' at the breakout moment.
Top row = breakouts that ran (never retested, big win). Bottom row = breakouts that stalled
(retested, immediate entry lost). Same instrument (QQQ) so bar sizes are comparable.
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD  # noqa
import orb         # noqa

GREEN, RED, BLUE = "#1a9850", "#d73027", "#4575b4"
RUNNERS = [("QQQ", "2026-06-25"), ("QQQ", "2026-02-26"), ("QQQ", "2026-02-09")]
STALLERS = [("QQQ", "2026-05-19"), ("QQQ", "2026-03-03"), ("QQQ", "2026-02-17")]


def panel(ax, sym, day, kind):
    s = orb.build_setup(FD.load_intraday(sym)[day])
    o, H5, L5 = s["ordered"], s["H5"], s["L5"]
    bo, side = orb._breakout(s)
    for i, (_hm, op, hi, lo, cl) in enumerate(o):
        ax.plot([i, i], [lo, hi], color="#555", lw=0.6, zorder=1)
        ax.add_patch(Rectangle((i - 0.3, min(op, cl)), 0.6, abs(cl - op) or 0.01,
                     facecolor=(GREEN if cl >= op else RED), edgecolor="none", zorder=2))
    ax.axhspan(L5, H5, color=BLUE, alpha=0.12, zorder=0)
    ax.axhline(H5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    ax.axhline(L5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    # highlight the breakout bar
    bhi, blo = o[bo][2], o[bo][3]
    ax.add_patch(Rectangle((bo - 0.45, blo), 0.9, bhi - blo, facecolor="none",
                 edgecolor="#7b3294", lw=1.8, zorder=4))
    rng = H5 - L5
    bosize = bhi - blo
    ax.text(0.02, 0.97, f"{sym} {day}\nrange = ${rng:.2f}\nbreakout bar = ${bosize:.2f}\n"
            f"breaks {o[bo][0][:5]} {side}", transform=ax.transAxes, va="top", fontsize=8,
            bbox=dict(boxstyle="round", fc="white", ec=("#1a9850" if kind == "runner" else "#d73027")))
    ax.set_xticks(range(0, len(o), 20))
    ax.set_xticklabels([o[i][0][:5] for i in range(0, len(o), 20)], fontsize=7)
    ax.tick_params(labelsize=7)


if __name__ == "__main__":
    fig, axes = plt.subplots(2, 3, figsize=(17, 9))
    for ax, (sym, day) in zip(axes[0], RUNNERS):
        panel(ax, sym, day, "runner")
    for ax, (sym, day) in zip(axes[1], STALLERS):
        panel(ax, sym, day, "staller")
    axes[0][0].set_ylabel("RUNNERS (broke out & ran)", fontsize=11, color=GREEN, weight="bold")
    axes[1][0].set_ylabel("STALLERS (broke out & came back)", fontsize=11, color=RED, weight="bold")
    fig.suptitle("Is there a visible tell at the breakout? (purple box = the breakout bar)", fontsize=13)
    fig.tight_layout()
    p = os.path.join(STUDY, "charts_retest", "COMPARE_runners_vs_stallers.png")
    fig.savefig(p, dpi=110); plt.close(fig)
    print(p)
