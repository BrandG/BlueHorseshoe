"""Two scatters, 2025 (x) vs 2026 (y), one point per stock:
 LEFT  = Version B edge   -> random cloud (past winners don't persist -> picking them is noise)
 RIGHT = runner payoff    -> upward trend (runner size is a stable trait -> usable to pick names)
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
import analyze_basket as AB   # noqa
import pull_universe as PU    # noqa
from screen_universe import yr, pearson  # noqa

pts = []
for sym in PU.UNIVERSE:
    r = AB.per_symbol(sym)
    if not r["nbo"]:
        continue
    b25, b26 = yr(r["B"], "2025"), yr(r["B"], "2026")
    r25, r26 = yr(r["RUN"], "2025"), yr(r["RUN"], "2026")
    if None not in (b25, b26, r25, r26):
        pts.append((sym, b25, b26, r25, r26))

fig, (axl, axr) = plt.subplots(1, 2, figsize=(16, 7.5))

# LEFT: Version B
b25 = [p[1] for p in pts]; b26 = [p[2] for p in pts]
axl.scatter(b25, b26, s=40, color="#888")
axl.axhline(0, color="#333", lw=0.8); axl.axvline(0, color="#333", lw=0.8)
axl.set_title(f"Tradeable edge (Version B): 2025 vs 2026\nr = {pearson(b25, b26):+.2f}  "
              f"-> does NOT persist (picking past winners = noise)", fontsize=11)
axl.set_xlabel("2025 edge (bps)"); axl.set_ylabel("2026 edge (bps)")
for s, x, y, *_ in pts:
    if x > 0 and y > 0:
        axl.annotate(s, (x, y), fontsize=8, color="#1a9850", weight="bold")

# RIGHT: runner payoff
r25 = [p[3] for p in pts]; r26 = [p[4] for p in pts]
axr.scatter(r25, r26, s=40, color="#1a9850")
lo, hi = 0, max(max(r25), max(r26)) * 1.05
axr.plot([lo, hi], [lo, hi], color="#bbb", ls="--", lw=1)
axr.set_title(f"Runner payoff: 2025 vs 2026\nr = {pearson(r25, r26):+.2f}  "
              f"-> DOES persist (runner size is a stable stock trait)", fontsize=11)
axr.set_xlabel("2025 runner payoff (bps)"); axr.set_ylabel("2026 runner payoff (bps)")
for s, _, _, x, y in pts:
    if x > 80 or y > 90:
        axr.annotate(s, (x, y), fontsize=8, color="#333", weight="bold")

fig.suptitle("You can't pick stocks by past profit (left), but you CAN by runner-richness (right)",
             fontsize=13)
fig.tight_layout()
p = os.path.join(STUDY, "charts_retest", "SCREEN_persistence.png")
fig.savefig(p, dpi=110); plt.close(fig)
print(p)
