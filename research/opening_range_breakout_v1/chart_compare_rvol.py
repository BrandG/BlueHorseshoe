"""Volume redone CAUSALLY. Baseline = average volume at each minute over the prior 20 trading
days (relative volume / RVOL) -- known at the open, no look-ahead. Orange line = that typical
by-minute profile; grey bars = today. RVOL at breakout = today's breakout-bar volume / typical
volume at that same minute. Does a runner break heavier-than-normal and a staller not?
"""
import os, sys, json, glob
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
sys.path.insert(0, STUDY)
import data as FD  # noqa
import orb         # noqa

GREEN, RED, BLUE, PURPLE, ORANGE = "#1a9850", "#d73027", "#4575b4", "#7b3294", "#e6820a"
RUNNERS = [("QQQ", "2026-06-25"), ("QQQ", "2026-02-26"), ("QQQ", "2026-02-09")]
STALLERS = [("QQQ", "2026-05-19"), ("QQQ", "2026-03-03"), ("QQQ", "2026-02-17")]
_CACHE = {}


def all_vol(sym):
    if sym in _CACHE:
        return _CACHE[sym]
    by = {}
    for p in glob.glob(os.path.join(FD.C.PRIMARY_CACHE_DIR, f"{sym}_2*.json")):
        for stamp, b in json.load(open(p)).get("Time Series (1min)", {}).items():
            d, hm = stamp.split(" ")
            if hm <= "11:00:00":
                by.setdefault(d, {})[hm] = float(b["5. volume"])
    _CACHE[sym] = by
    return by


def typical_profile(sym, day, lookback=20):
    by = all_vol(sym)
    prior = [d for d in sorted(by) if d < day][-lookback:]
    prof = {}
    for hm in by[day]:
        vals = [by[d][hm] for d in prior if hm in by[d]]
        if vals:
            prof[hm] = sum(vals) / len(vals)
    return prof


def draw(pax, vax, sym, day, kind):
    s = orb.build_setup(FD.load_intraday(sym)[day])
    o, H5, L5 = s["ordered"], s["H5"], s["L5"]
    bo, side = orb._breakout(s)
    today = all_vol(sym)[day]
    prof = typical_profile(sym, day)
    vols = [today.get(b[0], 0) for b in o]
    typ = [prof.get(b[0], float("nan")) for b in o]

    for i, (_hm, op, hi, lo, cl) in enumerate(o):
        pax.plot([i, i], [lo, hi], color="#555", lw=0.6, zorder=1)
        pax.add_patch(Rectangle((i - 0.3, min(op, cl)), 0.6, abs(cl - op) or 0.01,
                      facecolor=(GREEN if cl >= op else RED), edgecolor="none", zorder=2))
    pax.axhspan(L5, H5, color=BLUE, alpha=0.12, zorder=0)
    pax.axhline(H5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    pax.axhline(L5, color=BLUE, lw=0.8, ls="--", alpha=0.6)
    pax.add_patch(Rectangle((bo - 0.45, o[bo][3]), 0.9, o[bo][2] - o[bo][3], facecolor="none",
                  edgecolor=PURPLE, lw=1.8, zorder=4))

    colors = ["#bbb"] * len(vols); colors[bo] = PURPLE
    vax.bar(range(len(vols)), vols, color=colors, width=0.8, zorder=2)
    vax.plot(range(len(typ)), typ, color=ORANGE, lw=1.5, zorder=3)   # causal typical-by-minute
    bhm = o[bo][0]
    rvol = today[bhm] / prof[bhm] if prof.get(bhm) else float("nan")
    ec = GREEN if kind == "runner" else RED
    pax.text(0.02, 0.97, f"{sym} {day}\nbreaks {bhm[:5]} {side}\n"
             f"RVOL at breakout = {rvol:.1f}x", transform=pax.transAxes, va="top",
             fontsize=8, bbox=dict(boxstyle="round", fc="white", ec=ec))
    for a in (pax, vax):
        a.set_xticks(range(0, len(o), 20))
        a.set_xticklabels([o[i][0][:5] for i in range(0, len(o), 20)], fontsize=7)
        a.tick_params(labelsize=7)
    return rvol


if __name__ == "__main__":
    fig, axes = plt.subplots(4, 3, figsize=(17, 11),
                             gridspec_kw=dict(height_ratios=[3, 1, 3, 1]))
    rs = [draw(axes[0][c], axes[1][c], s, d, "runner") for c, (s, d) in enumerate(RUNNERS)]
    ss = [draw(axes[2][c], axes[3][c], s, d, "staller") for c, (s, d) in enumerate(STALLERS)]
    axes[0][0].set_ylabel("RUNNERS price", color=GREEN, fontsize=10, weight="bold")
    axes[1][0].set_ylabel("volume", fontsize=9)
    axes[2][0].set_ylabel("STALLERS price", color=RED, fontsize=10, weight="bold")
    axes[3][0].set_ylabel("volume", fontsize=9)
    fig.suptitle(f"CAUSAL volume (orange = typical-by-minute, prior 20 days).  "
                 f"Runner RVOL: {[round(x,1) for x in rs]}   Staller RVOL: {[round(x,1) for x in ss]}",
                 fontsize=12)
    fig.tight_layout()
    p = os.path.join(STUDY, "charts_retest", "COMPARE_rvol.png")
    fig.savefig(p, dpi=110); plt.close(fig)
    print(p)
    print("runner RVOL:", [round(x, 2) for x in rs])
    print("staller RVOL:", [round(x, 2) for x in ss])
