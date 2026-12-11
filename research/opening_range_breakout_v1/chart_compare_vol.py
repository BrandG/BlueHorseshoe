"""Same runners-vs-stallers sheet, now WITH volume under each, to see if the runner breakouts
come on a volume surge the stallers lack. Surge ratio = breakout-bar volume / median morning bar."""
import os, sys, json, glob, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD  # noqa
import orb         # noqa

GREEN, RED, BLUE, PURPLE = "#1a9850", "#d73027", "#4575b4", "#7b3294"
RUNNERS = [("QQQ", "2026-06-25"), ("QQQ", "2026-02-26"), ("QQQ", "2026-02-09")]
STALLERS = [("QQQ", "2026-05-19"), ("QQQ", "2026-03-03"), ("QQQ", "2026-02-17")]


def vol_by_hm(sym, day):
    ym = day[:7]
    out = {}
    for p in glob.glob(os.path.join(FD.C.PRIMARY_CACHE_DIR, f"{sym}_{ym}.json")):
        for stamp, b in json.load(open(p)).get("Time Series (1min)", {}).items():
            d, hm = stamp.split(" ")
            if d == day:
                out[hm] = float(b["5. volume"])
    return out


def draw(pax, vax, sym, day, kind):
    s = orb.build_setup(FD.load_intraday(sym)[day])
    o, H5, L5 = s["ordered"], s["H5"], s["L5"]
    bo, side = orb._breakout(s)
    vmap = vol_by_hm(sym, day)
    vols = [vmap.get(b[0], 0) for b in o]

    for i, (_hm, op, hi, lo, cl) in enumerate(o):
        pax.plot([i, i], [lo, hi], color="#555", lw=0.6, zorder=1)
        pax.add_patch(Rectangle((i - 0.3, min(op, cl)), 0.6, abs(cl - op) or 0.01,
                      facecolor=(GREEN if cl >= op else RED), edgecolor="none", zorder=2))
    pax.axhspan(L5, H5, color=BLUE, alpha=0.12, zorder=0)
    pax.axhline(H5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    pax.axhline(L5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    pax.add_patch(Rectangle((bo - 0.45, o[bo][3]), 0.9, o[bo][2] - o[bo][3], facecolor="none",
                  edgecolor=PURPLE, lw=1.8, zorder=4))

    med = st.median([v for v in vols if v > 0]) or 1
    surge = vols[bo] / med
    colors = ["#bbb"] * len(vols)
    colors[bo] = PURPLE
    vax.bar(range(len(vols)), vols, color=colors, width=0.8)
    vax.axhline(med, color="#333", lw=0.7, ls=":")
    ec = GREEN if kind == "runner" else RED
    pax.text(0.02, 0.97, f"{sym} {day}\nbreaks {o[bo][0][:5]} {side}\n"
             f"breakout-bar volume = {surge:.1f}x typical", transform=pax.transAxes, va="top",
             fontsize=8, bbox=dict(boxstyle="round", fc="white", ec=ec))
    for a in (pax, vax):
        a.set_xticks(range(0, len(o), 20))
        a.set_xticklabels([o[i][0][:5] for i in range(0, len(o), 20)], fontsize=7)
        a.tick_params(labelsize=7)
    return surge


if __name__ == "__main__":
    fig, axes = plt.subplots(4, 3, figsize=(17, 11),
                             gridspec_kw=dict(height_ratios=[3, 1, 3, 1]))
    rs, ss = [], []
    for c, (sym, day) in enumerate(RUNNERS):
        rs.append(draw(axes[0][c], axes[1][c], sym, day, "runner"))
    for c, (sym, day) in enumerate(STALLERS):
        ss.append(draw(axes[2][c], axes[3][c], sym, day, "staller"))
    axes[0][0].set_ylabel("RUNNERS price", color=GREEN, fontsize=10, weight="bold")
    axes[1][0].set_ylabel("volume", fontsize=9)
    axes[2][0].set_ylabel("STALLERS price", color=RED, fontsize=10, weight="bold")
    axes[3][0].set_ylabel("volume", fontsize=9)
    fig.suptitle(f"Volume at the breakout (purple bar).  Runner surges: {[round(x,1) for x in rs]}   "
                 f"Staller surges: {[round(x,1) for x in ss]}", fontsize=12)
    fig.tight_layout()
    p = os.path.join(STUDY, "charts_retest", "COMPARE_volume.png")
    fig.savefig(p, dpi=110); plt.close(fig)
    print(p)
    print("runner breakout-volume surges:", [round(x, 2) for x in rs])
    print("staller breakout-volume surges:", [round(x, 2) for x in ss])
