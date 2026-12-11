"""Bar chart: runner payoff (the prize) and Ver B (the tradeable result today), ETFs vs stocks.
Shows the runner payoff jumping 3-4x on individual movers vs index ETFs."""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
STUDY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.join(STUDY, "..", "opening_range_fade_v1"))
import analyze_basket as AB  # noqa

ETFS = ["SPY", "QQQ", "IWM"]
STOCKS = ["TSLA", "NVDA", "AMD", "AAPL", "META", "IBM"]


def avg(rows):
    return sum(v for _y, v in rows) / len(rows) if rows else 0


if __name__ == "__main__":
    syms = ETFS + STOCKS
    run_bps, b_bps = [], []
    for s in syms:
        r = AB.per_symbol(s)
        run_bps.append(avg(r["RUN"]))
        b_bps.append(avg(r["B"]))
    x = range(len(syms))
    fig, ax = plt.subplots(figsize=(13, 7))
    ax.bar([i - 0.2 for i in x], run_bps, 0.4, label="RUNNERS (breakouts that ran) — the prize",
           color=["#7fb3d5"] * 3 + ["#1a9850"] * 6)
    ax.bar([i + 0.2 for i in x], b_bps, 0.4, label="Ver B retest (tradeable result today)",
           color="#bbb")
    for i, v in enumerate(run_bps):
        ax.text(i - 0.2, v + 1, f"{v:+.0f}", ha="center", fontsize=8, weight="bold")
    ax.axvline(2.5, color="#333", ls="--", lw=1)
    ax.text(1, max(run_bps) * 0.95, "index ETFs", ha="center", fontsize=10, color="#555")
    ax.text(5.5, max(run_bps) * 0.95, "individual stocks", ha="center", fontsize=10, color="#1a9850", weight="bold")
    ax.axhline(0, color="#333", lw=0.8)
    ax.set_xticks(list(x)); ax.set_xticklabels(syms)
    ax.set_ylabel("avg net edge per trade (basis points of price)")
    ax.set_title("Breakout 'runner' payoff is 3–4x bigger on individual stocks than on index ETFs\n"
                 "(but the runners still need to be told apart from stallers at entry)", fontsize=12)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    p = os.path.join(STUDY, "charts_retest", "BASKET_runner_payoff.png")
    fig.savefig(p, dpi=110); plt.close(fig)
    print(p)
