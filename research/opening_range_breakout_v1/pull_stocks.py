"""Pull ~18 months of 1-min + daily bars for a diverse individual-stock basket, into the shared
study cache, so the opening-range breakout can be tested on movers (not just index ETFs)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "opening_range_fade_v1"))
import data as D

SYMS = ["TSLA", "NVDA", "AMD", "AAPL", "META", "IBM"]
MONTHS = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 7)]

if __name__ == "__main__":
    print(f"pulling {len(SYMS)} names x {len(MONTHS)} months into {D.C.PRIMARY_CACHE_DIR}", flush=True)
    fails = D.pull(SYMS, MONTHS, intraday=True, daily=True)
    print(f"DONE. fails: {fails}", flush=True)
