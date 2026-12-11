"""Concrete extreme-opening-RV days, runners vs stallers, drawn with the study's standard
candle+volume panels (orange = causal typical-by-minute profile). The point to eyeball: at
10-17x opening RV both outcomes exist and the opens look alike — huge first bars, then either
a clean trend (runner) or an immediate fade into the range (staller). RV level alone doesn't
pick between them on this mega-cap universe.

    ./run.sh python research/opening_range_breakout_v1/chart_opening_rv_examples.py
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import chart_compare_rvol as CR   # noqa

# (sym, day, opening-RV, netA bps) picked from opening_rv_trades.csv extremes
RUNNERS = [("MRVL", "2025-12-03"), ("IBM", "2025-01-30"), ("IBM", "2025-12-19")]
STALLERS = [("IBM", "2025-07-24"), ("META", "2025-10-30"), ("ABBV", "2025-12-19")]
RV = {("MRVL", "2025-12-03"): 10.1, ("IBM", "2025-01-30"): 8.8, ("IBM", "2025-12-19"): 12.0,
      ("IBM", "2025-07-24"): 16.9, ("META", "2025-10-30"): 15.4, ("ABBV", "2025-12-19"): 15.7}

if __name__ == "__main__":
    fig, axes = plt.subplots(4, 3, figsize=(17, 11),
                             gridspec_kw=dict(height_ratios=[3, 1, 3, 1]))
    for c, (s, d) in enumerate(RUNNERS):
        CR.draw(axes[0][c], axes[1][c], s, d, "runner")
        axes[0][c].set_title(f"opening RV = {RV[(s, d)]:.0f}x  ->  RAN", fontsize=10,
                             color=CR.GREEN)
    for c, (s, d) in enumerate(STALLERS):
        CR.draw(axes[2][c], axes[3][c], s, d, "staller")
        axes[2][c].set_title(f"opening RV = {RV[(s, d)]:.0f}x  ->  STALLED", fontsize=10,
                             color=CR.RED)
    axes[0][0].set_ylabel("RUNNERS price", color=CR.GREEN, fontsize=10, weight="bold")
    axes[1][0].set_ylabel("volume", fontsize=9)
    axes[2][0].set_ylabel("STALLERS price", color=CR.RED, fontsize=10, weight="bold")
    axes[3][0].set_ylabel("volume", fontsize=9)
    fig.suptitle("EXTREME opening-RV days (8-17x normal first-5-min volume): top row ran, "
                 "bottom row stalled.  Same tell, both outcomes — RV alone doesn't separate.",
                 fontsize=12)
    fig.tight_layout()
    p = os.path.join(STUDY, "charts_retest", "OPENING_RV_examples.png")
    fig.savefig(p, dpi=110)
    plt.close(fig)
    print(p)
