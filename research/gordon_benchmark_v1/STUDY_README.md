# gordon_benchmark_v1

> Gordon measured on the SAME yardstick as the vendors, plus a selection-edge test.
> Start every session by re-reading this file.

## Product
GORDON (US equities). Two questions, one harness (`research/ewf_call_scoring_v1/scoring.py`):
1. **Benchmark** — on the identical rule used for the Elliott Wave vendors, what does
   Gordon score? (`score_gordon.py`)
2. **Selection edge** — does the ranker actually rank? (`selection_edge.py`)

## Method (identical to the vendor rule, deliberately)
Reference = next daily OPEN after the pick date; target = `take_profit_t1`;
stop = `stop_loss`; 30 trading days; ambiguous scored -1R; trend + coin-flip nulls;
random-null canary. **This is NOT the backtest** — it strips out limit fills, hold-day
caps, trailing stops and sizing on purpose, because that is the only way to put a vendor
and a system on the same footing.

SEs are **clustered by batch_date**: signals from one run share that day's market move,
which is the dominant correlation. A naive iid SE on 135k rows is wildly overconfident.

## Result 1 — benchmark (n=1,076 published ideas from `trade_ideas`)

| | n | mean R | CI95 | gradeable |
|---|---:|---:|---|---:|
| **Gordon** | 1,076 | **-0.0011** | [-0.062, +0.060] | **93.7%** |
| EWF | 1,067 | +0.0155 | [-0.044, +0.075] | 30.1% |
| EWI | 0 | — | — | 0.0% |

Gordon and EWF are **statistically indistinguishable from each other and from zero** on
this yardstick. Decision content: paying $1,200-4,800/yr for EWF buys nothing Gordon does
not already produce. Gordon also commits to a falsifiable number on 94% of picks vs 30%.

## Result 2 — selection edge (n=134,889 signals from `journal_signals`)

**The composite scorer does NOT rank. The ML overlay does — but only in one place.**

| ranker | strategy | top-vs-bottom decile | verdict |
|---|---|---|---|
| `composite_score` / `rank` | baseline | **-0.268R** (SE 0.048) | **INVERTED** — worst decile earns most |
| `composite_score` / `rank` | mean_reversion | -0.099R (SE 0.050) | flat (Spearman p=0.24) |
| `ml_win_probability` | baseline | **+0.400R** (SE 0.055) | orders correctly |
| `ml_win_probability` | mean_reversion | -0.047R (SE 0.054) | no edge |

`rank` and `composite_score` produce identical tables — rank is a pure function of the
score, so they are one test, not two. This **confirms the `-o` optimizer retirement**
(CLAUDE.md, 2026-06-11): the additive scorer has no selection edge, and on baseline it is
mildly *inverted*.

### The ML result needed two confounds stripped before it could be believed
1. **Outcome mix.** 78% of the top ML decile's +0.41R comes from **timeouts** (31% of its
   rows, mean +1.02R), not target hits. It wins 39% of the time — a hit rate *below* the
   bottom decile's 62.5%.
2. **Geometry.** The top ML decile is a structurally different population: median stop
   distance **1.69% vs ~4.0%** everywhere else, R:R 1.19 vs 0.50. Mean R is not comparable
   across buckets with different risk units.

Stratifying on stop distance and re-running the ML decile test **within** each stratum:

| stratum | n | median risk | top decile | bottom decile | diff |
|---|---:|---:|---:|---:|---|
| tight stop | 18,666 | 2.47% | +0.431 | -0.064 | **+0.494 (SE 0.089) SIGNIFICANT** |
| mid | 18,665 | 3.90% | +0.005 | +0.042 | -0.037 (ns) |
| wide stop | 18,666 | 4.67% | -0.019 | +0.067 | -0.086 (ns) |

**The ML edge is real but narrow: it lives entirely in tight-stop baseline setups.**
Elsewhere the overlay adds nothing. Temporal split holds — baseline top-ML-decile scored
+0.585 (2022) and +0.323 (2026), both CIs excluding zero, in two disjoint regimes.

## RESULT 2 CORRECTED 2026-08-05 — the ML edge does NOT survive validation

**The point-in-time check failed.** ObjectId `generation_time` vs `batch_date` shows the
56,314 rows dated **2022 were written 1,490-1,581 days later** (clustered 2026-05-29 →
06-03) — backfilled by a 2026 model that had already seen 2022 outcomes. Straight leakage.
The contaminated leg scored **+0.585R vs +0.323R** on the clean leg; scoring *higher* on the
leaked half is the signature.

Re-run on clean (2026, 1-4 day write lag) baseline signals only, n=38,272:

| stratum | top-vs-bottom | verdict |
|---|---|---|
| tight stop | +0.316 (SE 0.118) | SIG — but see split |
| mid | -0.116 (SE 0.091) | ns |
| wide stop | **-0.187 (SE 0.061)** | **SIG INVERTED** |
| tight, 2026 **H1** | **-0.028 (SE 0.179)** | **ns** |
| tight, 2026 **H2** | +0.763 (SE 0.151) | SIG |

**The entire clean edge lives in one six-month window.** H1 is flat. That fails the
A-and-B standard, and a significantly *inverted* wide-stop stratum is incoherent for a
model meant to rank. **Verdict: no validated ML selection edge. Do not trade it.**

Result 1 (benchmark) and the composite-scorer finding are **unaffected**: those fields are
deterministic, so recomputing them is a legitimate backtest of current logic, not leakage.
A *trained model* is the thing that cannot be backfilled.

## Superseded caveats (kept for the record)
- **Point-in-time integrity of `ml_win_probability`.** If the ML model was ever retrained
  on full history and the journal backfilled, this entire result is leakage. The rows are
  *supposed* to record what was computed at each `-p` run — confirm that before acting.
- Residual geometry confounding: three strata do not fully control; within "tight stop"
  the top ML decile is still the tightest. A matched-pairs design would settle it.
- The R unit assumes risk-based sizing. Gordon sizes by `position_size_dollars`, so a
  +0.5R edge on a 1.7% stop is NOT the same money as +0.5R on a 4% stop unless sizing
  changes.
- Coverage gap: `journal_signals` holds only 2022 (54 dates) and 2026 (61 dates). Nothing
  2023-2025, despite the collection spanning those years.

## Result 3 — the baseline ranker is ANTI-SELECTIVE (2026-08-05, via codex)

Paired per-batch test (`rank_vs_random.py`): for each `-p` run, mean R of the published
top-10 minus the mean R of that batch's whole eligible pool (= expected value of a random
10-pick). Each batch is one observation, so date-clustering is structural.

| split | n batches | top-10 vs random | bottom-10 vs random |
|---|---:|---:|---:|
| **All** | 114 | **-0.183R** (SE 0.031) SIG | -0.005 (ns) |
| 2022 | 54 | -0.223R SIG | -0.122R SIG |
| 2026 (clean) | 60 | -0.147R SIG | +0.101R (ns) |
| 2026 H1 | 30 | -0.262R SIG | +0.126R (ns) |
| 2026 H2 | 30 | -0.032R (ns) | +0.076R (ns) |

**Negative in every split**, significant in 3 of 4, pooled CI [-0.243, -0.123]. Holds in
2022 AND in clean point-in-time 2026 — unlike the ML result, it does not rest on one
window. Bottom-10 is flat vs random, so ranking is not merely noisy: **the top is
specifically poisoned.** Following the ranker costs ~0.18R/trade vs drawing blind from the
same pool.

Consistent with the decile table (rank bucket 0 = -0.009 vs population +0.070), and more
extreme for the narrower top-10 slice.

**Open: selection or geometry?** Top-ranked picks also carry different bracket geometry
(payoff W ~0.56 at the top vs ~0.77 mid-table). The *finding* is valid either way for the
"top-10 or random?" decision, but the *fix* differs: bad names -> replace the score;
bad bracket placement -> fix target/stop assignment. Untested.

Caveat: measured on the vendor yardstick (30td, next-open entry), not the live execution
path. A ranker that sorted well should beat its own pool on almost any outcome measure.

## Files
- `rank_vs_random.py` — paired per-batch top-10 vs pool test (written by codex).
- `score_gordon.py` — benchmark vs vendors on the identical rule.
- `selection_edge.py` — decile tests for rank / composite_score / ml_win_probability.
  Memory-safe (one symbol's bars at a time); refuses to reuse a partial smoke-run cache.

## Status
OPEN. Next: verify point-in-time integrity, then test whether
`baseline AND tight stop AND top-ML-decile` is tradeable after costs.
