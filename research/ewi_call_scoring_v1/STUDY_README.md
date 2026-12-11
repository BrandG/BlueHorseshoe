# ewi_call_scoring_v1

> Second vendor through the harness built in `research/ewf_call_scoring_v1/`.
> Start every session by re-reading this file.

## Product
Vendor evaluation — **Elliott Wave International** (elliottwave.com), Robert Prechter's
firm and the category leader. Run as a direct comparison to `ewf_call_scoring_v1`: same
methodology, bigger name, higher price. The question behind it: is the EWF null specific
to EWF, or does it hold across Elliott Wave as practised commercially?

## Question
Can a prospective subscriber evaluate EWI's forecasting record **before paying**, using
their public archive — and if so, do those calls make money?

## Result / Verdict (2026-08-04)

**The record cannot be evaluated at all. EWI's public archive contains ZERO gradeable
forward calls.**

| | EWI | EWF (for comparison) |
|---|---|---|
| posts in archive | 826 (2018-2026, 823 of them 2023+) | 7,540 (2011-2026) |
| forward-looking at all | 113 = **13.7%** | 6,407 = 85% |
| state any target | **4** | 2,829 |
| state any invalidation | **1** | 4,397 |
| **complete tradeable call** | **0 = 0.0%** | 2,439 = 32% |

The four posts that mention a target do not survive inspection: the ASML post yields a
"target" of 100 for a stock the same post says peaked at **1022** — a number lifted from
narrative, not a trade level. None of the four state an invalidation. The true count of
calls a reader could have acted on is **zero**.

### This is a DIFFERENT failure mode from EWF
- **EWF** publishes genuine forward analysis publicly, but three quarters of it is
  incomplete (no target, no invalidation, or hedged both ways). The gradeable quarter
  shows no edge.
- **EWI** publishes almost no forward calls at all. Their public output is method
  education ("How to Use Elliott Wave Channels"), socionomics commentary ("Why Socialism
  and Communism Are Surging Now"), and — most often — **retrospective advertising that
  quotes a call made privately to subscribers after the outcome is known**:
  > "our Crypto Junctures service highlighted this setup for subscribers... Result: PENGU
  > TRIPLED in 3 weeks", "Today, CHYM is 10+% higher", "Wave Finder NAILS the rally in GM"

  Those are not forecasts. No reader could have acted on them at publication, and they are
  a selected sample of wins. The extraction prompt marks them `is_forecast=false` on
  purpose — letting them in would have imported EWI's own highlight reel as if it were a
  public track record, biasing the result hard in their favour.

### Consumer read
**EWI's public record is unfalsifiable by construction** — not because the calls are
hedged, but because there are no public calls. Their forward output sits entirely behind
the paywall, and the free tier is the highlight reel. You cannot check the product before
buying it; you would be paying to find out.

That is a stronger negative than EWF's. EWF at least let the public grade them, and graded
out at zero edge. EWI does not offer the option.

## What this cost, and why the screen is the point
Full archive scrape (826 posts, ~2 min) + 42 codex calls. **No price join was needed** —
with zero gradeable calls there is nothing to score, so the study terminates at the funnel.
This is exactly the cheap first screen recommended at the end of ewf_call_scoring_v1:
*"what fraction of your calls can even be graded?"*, answerable before spending anything
on price data.

## Method notes / guardrails
- **The zero was verified, not assumed.** The identical completeness function run against
  the EWF corpus returns 2,439 complete calls (32%), so a zero on EWI is the vendor, not a
  bug. Individual posts were then read by hand to confirm they genuinely state no levels.
- A regex pre-screen suggested 4-7% gradeable and was **wrong** — it tagged a retrospective
  ad as a forward call because the outcome was phrased "Today, CHYM is 10+% higher" rather
  than any keyword in the pattern. Regex is not the instrument; the extractor is.
- The HTML site 403s non-browser requests, but the WP REST API serves FULL content
  (verified: longest post 8,476 chars), so short bodies are real, not truncation.
- Extraction: codex exec, batch 20, exact-id-set integrity gate. 826/826, zero errors.

## Files
- `scrape_posts.py` — WP REST pull + compile to `data/ewi_posts.parquet`.
- `extract_prompt.md` — vendor-neutral v1, adapted from EWF v3. The load-bearing addition
  is the resolved-vs-forward rule that rejects retrospective subscriber-call marketing.
- `extract_calls.py`, `engines.py` — copied from the EWF study; the posts-parquet lookup
  was generalised to glob `*_posts.parquet` so the harness is no longer vendor-tied.

## Status
CLOSED. No performance verdict is possible or attempted — with n=0 there is nothing to
score, and any "mean R" computed from a handful of narrative numbers would be noise
dressed as a finding.
