# Runner-Tell Catalog — internet discovery sweep (2026-07-06)

Deep-research sweep (104 agents, 22 sources fetched, 102 claims extracted, 25 verified by
3-vote adversarial panels → 23 confirmed / 2 refuted → 9 synthesized findings).
Question: every distinct claimed real-time "this breakout will RUN" tell, discovered open-endedly
(no candidate list supplied), with popularity + evidence quality + real-time computability.

Feeds the ORB runner-tell hunt (`SESSION_HANDOFF.md` queued work). Our data: 1-min OHLCV,
SPY/QQQ/IWM + 42-name universe, 2025-01…2026-06, in `research/opening_range_fade_v1/.cache/`.

## Verified tells (survived adversarial verification)

### TELL 1 — Opening-range Relative Volume ("stocks in play") ★ best-evidenced, most popular
- **Definition:** first-5-min volume ÷ 14-day average of first-5-min volume.
- **Evidence:** SSRN 4729284 (Zarattini/Barbon/Aziz, CRSP survivorship-free, 2016–2023, net of
  commissions): PnL monotonic in RV — <100% RV → −0.02R/trade; >100% → +0.08R; >30× → +0.38R.
  Top-20 RV names daily (price>$5, 14d vol>1M sh, ATR14>$0.50): 1,637% total, Sharpe 2.81,
  ~36% ann. alpha, beta≈0. Independent QuantConnect replication: Sharpe 2.396, beta −0.042.
- **Popularity:** very high (SSRN, QuantConnect, QuantifiedStrategies, Concretum, CXO, Wealth-Lab,
  Bear Bull Traders).
- **Caveats:** preprint; Aziz sells the concept; slippage unmodeled; ~17% win rate (runners carry
  it); community flags weak out-of-2016 years. Skeptical counterpart verified: same ORB on ALL
  liquid stocks = Sharpe 0.48, 41.4% hit, 29%/8yr — the breakout alone is nearly worthless.
- **Us:** ⚠️ DIFFERENT from the causal same-minute RVOL we tested (blank). This is a *daily-scale*
  opening-volume abnormality, cross-sectional. Directly computable from our cache. **Top candidate.**

### TELL 2 — RVOL ≥ ~1.5 at the breakout moment (folk-wisdom king)
- **Definition:** relative volume vs trailing same-time-of-day baseline ≥1.5 during the break.
- **Claimants:** SMB Capital, ForexTester, TradingView script authors, TradingSim, TrendSpider,
  ChartsWatcher, altFINS, Plus500 (6+ independent communities; no claimant backtest).
- **Third-party backtest (ChartsWatcher/LuxAlgo, 1,872 breakouts, 50 S&P names, 2024–26):**
  RVOL 1.5–2.0 → 58.8% 3-day follow-through, +0.76% avg 5-day vs 53.3%/+0.26% at 0.8–1.5;
  <0.5 → 40%. **NOT monotonic: >2.0 weakens (exhaustion)** — tension with Tell 1's rise-to-30×
  (different horizons?). Open question worth testing ourselves.

### TELL 3 — VWAP-side alignment (very popular, anecdote-grade)
- **Definition:** price on breakout side of session VWAP at the break (long above / short below);
  strongest form = holding above both OR level AND VWAP on sustained abnormal volume. "Stacked"
  VWAP+RVOL is the standard max-filter config in the TradingView ORB ecosystem.
- **Claimants:** SMB, ≥3 independent TradingView authors, ForexTester, Sahi, ChartingLens, Equiti,
  TradingSim, MQL5. Zero backtests; one ORB+VWAP+volume script reportedly negative long-run.
- **Us:** trivially computable (cum PV/cum V from 9:30). Close cousin of Brand's "day-direction
  context" idea.

### TELL 4 — Breakout MAGNITUDE (academic, regime-dependent)
- **Definition:** deeper into the daily-return tail = stronger continuation.
- **Evidence:** peer-reviewed (Holmberg/Lönnbark/Lundström, FRL 2013; crude futures 1983–2011):
  10%-tail→0.1%-tail entry raises long win 60.6%→71.3%, ret/trade 0.20%→0.40%; bootstrap
  p 0.0000–0.0147. **BUT** edge concentrated in volatile 2001–2011; 1992–2001 ≈ dead.
- **Us:** we tested breakout-bar size & OR width (blank) but NOT gap-inclusive move-from-open in
  units of the daily return distribution.

### TELL 5 — Close back INSIDE the range = failure tell (inverse runner signal)
- **Definition:** any candle closing back inside the OR box after entry → fade, exit fast.
  An entire counter-strategy (ORB fade) is built on this event.
- **Popularity:** 6+ independent sources (ForexTester, CrossTrade, ChartsWatcher, Build Alpha…);
  no backtests. Note: by our runner definition (never retests), this is near-tautological as a
  *label*, but as a *timed exit/flip trigger* it's testable.

### TELL 6 — Flat-top consolidation + visible seller → stop-cascade squeeze (most unconventional survivor, 2-1 vote)
- **Definition:** repeated rejection at one exact price (big visible offer); when it breaks,
  clustered buy-stops above trigger an explosive run. Ross Cameron/Warrior; echoed by Bear Bull,
  Bulls on Wall Street, StocksToTrade, Reddit. Mechanism has academic support (Osler, stop
  clustering) but pattern-level stats say ~47% win for ascending-triangle breaks; claimant paid
  $3M FTC settlement. Price-level part computable (repeated flat-high touches pre-break).

### TELL 7 — Qullamaggie PRECONDITION (night-before selection, single guru)
- **Definition:** daily chart: 30–100%+ move in past 1–3 months, then 2wk–2mo orderly tightening
  consolidation w/ higher lows; only top 1–2% of 1/3/6-month performers qualify. Then ORB trigger
  (first 1/5/60-min candle break). Evidence = personal track record only.
- **Us:** cross-sectional, computable from daily bars as of prior close. Rhymes with our finding
  that runner-richness is a stable *name trait* (semis/high-beta).

## Skeptical anchors (verified)
- **arXiv 2605.04004 (MNQ, 947 days, 5-min, 14 signal families):** NOTHING OHLCV-based clears
  2-pt costs on index futures; all ORB variants fail (best T=1.50, 2022 negative); bar-level
  volume spikes fail outright (T≈0). Positive control present (harness can detect real edges).
  → The runner edge is **cross-sectional stock selection (which name is abnormal today), not
  bar-pattern timing on a fixed instrument.** Matches our ETF/futures dead-ends exactly.
- Crude-oil magnitude edge regime-dependent (above).
- Unfiltered ORB ≈ worthless (above).

## Refuted (0-3 / 1-2 votes — don't inherit uncritically)
- Warrior low-float(<20M)+catalyst+clean-daily "momentum profile" scan (0-3).
- Warrior bull-flag "volume spike on first new high after 2-3 red low-vol pullback" entry (1-2).

## Extracted but NOT verified (budget cap — raw leads, evidence unchecked)
- **Cumulative NYSE $TICK** from open >+3,000 by 10:00 → "78% trend-day" (tosindicators). Needs
  internals feed; could proxy with our 42-name 1-min breadth.
- **NYSE $ADD** ±1,500 in first 60 min → "~70% trend day" (tosindicators). Same proxy idea.
- **9-SMA through middle of bars = chop** (EliteTrader folk).
- **Tape speed/aggression, CVD, stacked sweeping prints** (Bookmap, Humbled Trader) — needs tick/L2.
- **Timing:** "sweet spot = breakouts 5 min after open, edge only first ~25 min" (Trade-Ideas);
  "9:30 breakouts are bait" (investing.com).

## Open questions from the sweep
1. Any testable L2/tape tell anywhere? (Nothing survived; folklore is untested.)
2. Does RV monotonicity (esp. >30× bucket) survive slippage + post-2023 OOS?
3. Is low float just a proxy for high RV, or independent?
4. RVOL exhaustion >2.0 (ChartsWatcher) vs rise-to-30× (SSRN): horizon artifact or real?

## RS/CONTEXT angle — TESTED 2026-07-06: NULL on the semis cluster
`runner_context.py` on NVDA/AMD/MRVL/MU/INTC/AVGO/TSLA (2,447 breakouts). Three causal features
signed to breakout direction: gap alignment, RS vs SPY over the OPENING RANGE (pre-breakout;
first cut was mechanically ~always-positive — caught + fixed to OR-window), market tailwind (SPY
since-open at the break). Every Spearman within ±0.04; composite context score flat-to-inverted
(ctx3 0→3: 22/18/18/17% runners); features sign-flip across years. Concrete-example chart
(`charts_retest/CONTEXT_quadrant.png`, emailed) confirms visually: MRVL short RAN +219 while SPY
rose against it; AMD +15% gap w/ perfect context STALLED −220. Not a harness bug (features vary
correctly, base rate 18% matches, both years null independently).
**Meta-finding:** EVERY moment-of-breakout price/context tell is now blank — bar size, OR width,
breakout time, same-minute RVOL, opening-RV, gap/RS/market. Matches the catalog skeptic anchor:
the runner is not predictable from price at the breakout instant; edge (if any) is cross-sectional
name selection, not moment-of-break timing. Open doors: (A) exit economics — cut staller bleed,
keep the tail (VerA loses ~9bps; 82% non-runners drag it); (B) new data layer (options gamma /
$TICK breadth); (C) redefine the target from "never retests" (hindsight) to a first-passage
"+X·ATR before −Y·ATR" and re-hunt cheap features against that.

## Implications for our hunt (proposed test order)
1. **Opening-RV (Tell 1 construct)** — **TESTED 2026-07-06: FLAT on our universe.**
   `opening_rv.py` (13,991 breakouts): Spearman(RV, runner) = −0.003; runner rate ~19–22% in
   every bucket, both years; cross-sectional top-5 sign-flips between years. Tail INVERTS:
   RV≥10× → 8% runners (earnings + quad-witching mechanics; top-10 RV days all stalled).
   Why it differs from SSRN: their 30×+ "in play" names come from ranking ALL US stocks
   (small/mid-cap catalysts); a fixed mega-cap universe tops out ~17× and those are event days
   that chop. Matches ChartsWatcher's >2× exhaustion hint. Charts:
   `charts_retest/OPENING_RV_tell.png`, `OPENING_RV_examples.png` (emailed 2026-07-06).
   Door only reopens with a broad-universe daily scan (different data pull).
2. **VWAP-side + gap/day-direction context** (Tell 3 + Brand's context idea) — cheap, causal.
3. **Move-from-open in daily-σ units** (Tell 4, gap-inclusive — different from what we tested).
4. **Qullamaggie precondition** as a name-day filter (prior 1–3mo momentum + tightening range).
5. Breadth proxy for $TICK/$ADD from our own universe's 1-min bars.
