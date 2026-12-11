"""Pull 18 months of 1-min + daily bars for a diverse ~40-name liquid universe, so the breakout
can be screened across many stocks (with a 2025-train / 2026-holdout persistence check).
Already-cached names (the first basket) are skipped automatically."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "opening_range_fade_v1"))
import data as D

UNIVERSE = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "AMD", "AVGO", "NFLX",
    "INTC", "QCOM", "TXN", "MU", "MRVL",
    "JPM", "BAC", "GS", "MS", "V", "MA",
    "JNJ", "UNH", "PFE", "LLY", "ABBV",
    "XOM", "CVX",
    "BA", "CAT", "GE", "HON",
    "NKE", "SBUX", "MCD", "COST", "WMT", "HD",
    "IBM", "KO", "PG", "VZ",
]
MONTHS = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 7)]

if __name__ == "__main__":
    print(f"pulling {len(UNIVERSE)} names x {len(MONTHS)} months (cached names skip fast)", flush=True)
    fails = D.pull(UNIVERSE, MONTHS, intraday=True, daily=True)
    print(f"DONE. fails: {fails}", flush=True)
