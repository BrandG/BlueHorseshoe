"""Gradeability funnel (SPEC 5.1) — every post gets exactly one stage.

Runs WITHOUT a price join. The price-dependent stages (no-price-data,
insufficient-forward-data, levels-inconsistent) can only be reached by calls that already
carry a complete triple, so when the completeness stages consume everything the funnel is
final and no price data is needed. That is the point of the screen: answer
"what fraction of this vendor's calls can even be graded?" before spending on prices.

Run:  ./run_research.sh python research/ewi_call_scoring_v1/funnel.py
      ./run_research.sh python research/ewi_call_scoring_v1/funnel.py --compare ../ewf_call_scoring_v1
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "ewf_call_scoring_v1"))

NO_TEXT_LEN = 200

# order matters: first failing check wins, mirroring score_calls.classify_and_score
STAGES = ["not-a-forecast", "multi-scenario-hedge", "no-direction", "no-instrument",
          "no-zone", "no-target", "no-invalidation", "complete (-> price join)"]


def classify(rec: dict, text_len: float) -> str:
    if isinstance(rec.get("error"), str) and rec["error"]:
        return "not-a-forecast" if (text_len or 0) < NO_TEXT_LEN else "extract-error"
    if not rec.get("is_forecast"):
        return "not-a-forecast"
    if rec.get("multi_scenario"):
        return "multi-scenario-hedge"
    if rec.get("direction") not in ("long", "short"):
        return "no-direction"
    if not rec.get("instrument"):
        return "no-instrument"
    if rec.get("call_type") == "zone_reaction":
        if not rec.get("zone"):
            return "no-zone"
    elif not rec.get("targets"):
        return "no-target"
    if rec.get("invalidation") is None:
        return "no-invalidation"
    return "complete (-> price join)"


def funnel(study: Path) -> tuple[Counter, int]:
    calls = study / "data" / "calls.jsonl"
    posts = sorted((study / "data").glob("*_posts.parquet"))
    lens: dict[int, float] = {}
    if posts:
        meta = pd.read_parquet(posts[0], columns=["id", "text_len"])
        lens = dict(zip(meta.id, meta.text_len))
    c = Counter()
    n = 0
    with calls.open() as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            c[classify(r, lens.get(int(r["post_id"]), 9999))] += 1
            n += 1
    return c, n


def render(c: Counter, n: int, label: str) -> None:
    print(f"\n{label}   ({n} posts)")
    print(f"  {'stage':26} {'posts':>7}  {'% archive':>10}")
    print(f"  {'-'*26} {'-'*7}  {'-'*10}")
    remaining = n
    for s in STAGES + sorted(set(c) - set(STAGES)):
        if s not in c:
            continue
        v = c[s]
        mark = "  <== gradeable" if s.startswith("complete") else ""
        print(f"  {s:26} {v:7d}  {v/n:9.1%}{mark}")
        remaining -= v
    print(f"  {'-'*26} {'-'*7}  {'-'*10}")
    print(f"  {'gradeable':26} {c.get('complete (-> price join)', 0):7d}  "
          f"{c.get('complete (-> price join)', 0)/n:9.1%}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", default=None, help="another study dir to render alongside")
    args = ap.parse_args()

    c, n = funnel(HERE)
    render(c, n, f"FUNNEL — {HERE.name}")
    if args.compare:
        other = (HERE / args.compare).resolve()
        c2, n2 = funnel(other)
        render(c2, n2, f"FUNNEL — {other.name}")
        a = c.get("complete (-> price join)", 0) / n
        b = c2.get("complete (-> price join)", 0) / n2
        print(f"\n  gradeable rate: {HERE.name} {a:.1%}  vs  {other.name} {b:.1%}")


if __name__ == "__main__":
    main()
