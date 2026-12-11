# Runner-detection indicators claimed on the internet — COMPLETE EDITION (2026-07-06)

The answer to Brand's original request: every distinct indicator traders claim tells you, in
real time, that an intraday breakout will keep running instead of stalling — known to us or
not, with popularity. Edition 2 adds four supplemental sweeps (squeeze/options/dark-pool/social,
classical momentum schools, market mechanics, Market Profile & trend-day school) after the
penny-stock canary exposed coverage gaps in edition 1. ~110 distinct claimed tells.
NO verdicts — popularity is "how often repeated," not "works."

Popularity: ●●● widespread across many independent communities; ●● a few sources; ● one source.
✦ = new to our study (we've only tested: breakout-bar size, opening-range width, breakout
time-of-day, same-minute RVOL, opening-RV).
Coverage caveat: chatroom-native lore (Discord, private rooms, X archives) is systematically
under-indexed by web search; those claims surface here only when someone blogged them.

## A. Volume at/around the breakout (1-min OHLCV — we have this)
1. **RVOL ≥ ~1.5 at the break** ●●● — breakout on ≥1.5× normal volume for that time of day
   continues; weak volume = fake-out. (SMB, ForexTester, TradingView, TradingSim, TrendSpider, +)
2. **Opening relative volume ("stocks in play")** ●●● — first-5-min volume ÷ own 14-day average;
   rank the market daily, trade the extreme names. (SSRN 4729284, QuantConnect)
3. ✦ **Volume spike with no follow-through = stall** ●● — inverse tell. (EliteTrader)
4. ✦ **Premarket RVOL 3–5×** ●● — gap backed by heavy premarket tape is "real."
5. ✦ **Premarket volume as % of float** ● — ~10% of float traded premarket → float may turn
   over → outsized runner. (Warrior)

## B. Price structure & levels (1-min OHLCV — we have this)
6. **VWAP-side alignment** ●●● — take breaks only on VWAP's side; strongest = holding above both
   line and VWAP. (SMB, TradingView authors, brokers)
7. ✦ **VWAP separation vs hugging** ● — ≥0.3% away from VWAP in first 30 min and staying away =
   trend day; repeated crossing = chop. (tosindicators)
8. ✦ **Shallow first pullback** ● — first retrace <20–30% of the move = runner; >50% retrace of
   the first 30-min bar kills odds. (tosindicators; quantified cousin in §N.9)
9. ✦ **Confluence break** ●● — clearing the OR AND a bigger level (prior-day H/L, overnight H/L).
10. **Breakout magnitude** ●● — deeper into the daily-return tail = more continuation. (peer-reviewed, crude)
11. **Close back inside the range = failure** ●●● — canonical bail-out tell.
12. ✦ **Full-body close beyond the line + RSI 55–60** ● — wicks don't count.
13. ✦ **First red 1-min candle after entry = over; extension bar = sell into it** ● (Warrior exits)
14. ✦ **Higher-lows chain** ●● — each pullback bottoming higher = still running.
15. **Flat-top squeeze** ●● — repeated rejection at one price (visible seller); break ignites
    clustered buy-stops. (Warrior, Bear Bull, Reddit)
16. ✦ **Chop tells (inverse)** ●● — 9-SMA through mid-bar, flat MA slopes = nothing trends today.
17. ✦ **Multi-timeframe agreement** ●● — daily + hourly + 5-min aligned.

## C. Market internals (needs $TICK/$ADD feeds — proxyable with our 42-name breadth) — all ✦
18. **Cumulative $TICK** ●● — sum from open > +3,000 by 10:00 → claimed 78% trend day.
19. **"5/0 rule"** ● — ≥5 extreme $TICK prints (±1,000) one way, zero the other, first hour →
    claimed >80%; combined with #18 → claimed 91%. (tosindicators, method opaque)
20. **$ADD advance-decline** ●● — beyond ±1,500 in first hour → ~70% trend day; +$VOLD → >85%.
21. **Composite trend-day score** ● — 3-of-4 (break, VWAP separation, internals, shallow pullbacks) → >75%.

## D. Tape / order flow (needs tick or L2 — we don't have this) — all ✦
22. **Tape speed acceleration** ●●● — rapid-fire one-way prints = urgency, continuation.
23. **Buyers lifting the offer while price holds** ●● — claimed to show BEFORE price moves.
24. **Sweep vs crawl** ●● — fast big prints sweeping levels = real; slow small tape = false.
25. **Block prints** ●● — sudden 50k+ share prints = institutions aboard.
26. **Absorption** ●● — aggression that can't move price = hidden opposite side.
27. **Cumulative Volume Delta** ●● — CVD expanding with the break = quality; divergence = exhaustion.
28. **Held bid / held offer** ● — the level that won't break marks control.
29. Their own skeptics ●: HFT tape too fast/spoofed; tape = confirmation only.

## E. Which stock & why it's moving (daily bars + float/news)
30. **Catalyst presence & quality** ●●● — fundamental news makes runners; hype fades. "No
    catalyst, no trade."
31. **Low float** ●●● — <20M–100M floats are the big movers; sub-10M reverse most violently.
32. ✦ **"Alpha Predators"** ●● — high RVOL + unique catalyst = moves independently of the market. (Aziz)
33. ✦ **Gap size thresholds** ●● — >4% gaps go; <4% fill; <1% fill 60–70%.
34. ✦ **Premarket structure** ●● — holding near premarket highs / tight premarket flag =
    continuation; fading off them = steam gone.
35. **Qullamaggie precondition** ●● — 30–100%+ move in 1–3mo, then 2wk–2mo tightening
    consolidation; top 1–2% momentum names only; picked the night before.
36. ✦ **ATR prerequisite** ●● — the name must already move enough daily.

## F. Time & regime — all ✦
37. **The 9:35 sweet spot** ● — best breaks ~5 min after open; edge decays past minute 25–30. (Trade-Ideas)
38. **"Amateur hour" doctrine** ●● — the opposite: 9:30-area breaks are bait; durable moves
    visible only after ~10:30. (Kathy Lien) Both camps loud; can't both be right.
39. **Shorter opening range beats longer** ● — 5-min OR vastly outperformed 15/30/60 in the SSRN test.
40. **Volatility regime** ●● — runners in wild tape, fades in quiet tape.
41. ✦ **Midday decay** ●● — after ~11:30, signals distrusted.

---
# EDITION-2 ADDITIONS (supplemental sweeps, 2026-07-06)

## H. Short-interest / squeeze mechanics (needs SI/borrow feeds; stale daily except borrow) — all ✦
42. **Short interest ≥ 15–20% of float = "fuel"** ●●● — shorts become forced buyers; tiers
    10/20/30%+ near-canonical. (Schwab, Scanz, Meridian, StocksToTrade, r/shortsqueeze)
43. **Days-to-cover ≥ 5** ●●● — covering takes days, feeds the move; "5" is canonical.
44. **Borrow fee high or spiking** ●● — CTB >30–80% = "squeeze imminent"; intraday fee
    rate-of-change is the live version. (Ortex/Fintel culture)
45. **Utilization →100% / shares-to-borrow →0 intraday** ●● — no new shorts possible, covering
    is the only exit; watching availability tick to 0 is the live tell.
46. **Elevated FTDs** ●● (meme-culture only) — forced buy-ins pending; data 2–4 wks stale.
47. **Composite squeeze recipe** ●●● — SI>20% ∩ DTC>5 ∩ CTB>30% ∩ breakout = ignition. (scanner recipes)
48. **Float rotation count** ●● — session volume ÷ float; each full rotation = bag-holders
    replaced at higher prices, "still has fuel." (TradingSim, momo rooms)

## I. Options flow (needs options tape + chain — we don't have this) — all ✦
49. **Call sweeps at the ask** ●●● — someone paying up across venues NOW = continuation; the
    founding claim of the entire flow-service industry. (FlowAlgo, Unusual Whales, Cheddar, +)
50. **"Golden sweep"** ●● — sweep + ≥$1M premium + size > open interest (proves opening position).
51. **Repeated hits / "Steady" flow** ●● — same strike swept repeatedly with rising fills within
    ~60 min = a whale positioning. (BlackBoxStocks alert logic)
52. **Short-dated OTM concentration** ●● — millions in 0–7 DTE OTM calls = conviction bet on
    immediate continuation (0DTE noise acknowledged even by fans).
53. **Gamma squeeze / negative GEX** ●●● — dealers short gamma must buy as price rises,
    mechanically amplifying any breakout; detect via call volume ≥5× + OTM call OI ramp 5–15%
    above spot; + high SI = the GME template. (SpotGamma, MenthorQ, Unusual Whales)
54. **Call Wall break** ●● — max-call-gamma strike acts as a brake; punching THROUGH it removes
    the brake and the move accelerates. Pre-computable level each morning. (SpotGamma)

## J. Dark pool / off-exchange (needs TRF print feed) — all ✦
55. **DIX regime** ●● — dark-pool buying index >0.45 bullish / <0.40 bearish; daily/after-close
    only, a conditioning claim not a live tell. (SqueezeMetrics)
56. **Large dark print at/above the ask** ●● — institutional accumulation; break through the
    print level continues. (BlackBoxStocks, FlowAlgo; side is always inferred, sources concede)
57. **Dark print levels as magnets/support** ● — "bullish above, bearish below" the giant print;
    "signature prints" (repeated same-size blocks) as intent. (Kammerman "Stock Whisperer")
58. **Dark absorption** ● — huge dark sells print, price doesn't drop = supply absorbed → thin
    overhead → runner. (SignalPilot, suspiciously precise "+3–8% in 2–7 days")

## K. Social sentiment (needs Reddit/StockTwits APIs) — all ✦
59. **Mention-velocity spike** ●●● — ticker rocketing up the WSB/Reddit mention leaderboard
    while breaking out = retail waves incoming ("500% mention spike in 30 min precedes 5% move" —
    uncited). (ApeWisdom, Quiver, SwaggyStocks ecosystem)
60. **StockTwits trending / watcher velocity** ●● — crowd found the runner; runs while attention stays hot.
61. **NLP-weighted sentiment** ●● — mentions × scored bullishness; divergence (mentions up, price
    flat) claimed to precede pops. (vendor ML, no public tests)
62. COUNTER-EVIDENCE ●●: peer-reviewed studies find positions opened at PEAK WSB attention lose
    −8.5%; attention predicts volume/volatility, not direction; feeds trivially manipulated.

## L. The classical momentum schools (daily bars + benchmark — we have this)
63. **IBD 40%+ breakout volume** ●●● — base breakout on ≥40–50% above 50-day average volume is
    confirmed; below-average volume = usually false. THE classic confirmation rule. (O'Neil)
64. ✦ **RS line at new high BEFORE price ("blue dot")** ●●● — stock/SPX ratio making a 52-wk high
    before the price does = institutions accumulating → follow-through. (IBD/MarketSmith)
65. ✦ **Base count** ●● — breakouts from 1st–2nd bases run; 3rd–4th+ fail ("the third time is
    seldom a charm"). NOTE: directly contradicts #72 below — same variable, opposite sign.
66. ✦ **Post-breakout confirmation set** ●● — up days on rising volume after the break; holds the
    5% buy zone; ≥20% gain within 3 weeks = monster flag (8-week hold rule); stalls-and-goes-red
    within 1–2 days on volume = faulty. (IBD canon)
67. **Minervini VCP** ●●● — 2–6 successively HALVING pullbacks (18%→12%→6%) + volume dry-up at
    the pivot = supply absorbed → breakout meets no sellers. Dominant swing-breakout template of
    the era. Evidence = his audited championships, zero published signal backtests.
68. ✦ **"Tennis ball action"** ●● — first post-break pullback on light volume snaps back to highs
    within days = runner; stays down ("egg") = failure. (Minervini, T+1..T+10 tell)
69. ✦ **"Squat" recovery window** ● — same-day fallback into range isn't failure IF it reclaims
    the pivot within 1–2 days (up to ~10 in a bull market). (Minervini)
70. **Weinstein Stage 2 break** ●●● — break above a flattening/rising 30-week MA on 2–3× average
    volume + positive Mansfield RS; retest on light volume that holds strengthens it. Community
    applies the same template fractally intraday (30-period MA on any frame).
71. ✦ **Intraday RS vs SPY ("green while SPY red")** ●●● — up/at highs while SPY is down = being
    bought against the tide → leads when market turns. Probably the most common intraday tell in
    existence; SMB formalizes as VWAP-hold asymmetry (name holds VWAP, SPY can't).
72. ✦ **"Former runners run again"** ●●● (small-cap rooms) — tickers with prior big spikes run
    again on new catalysts (traders remember; self-fulfilling). No thresholds ever specified.
    (Sykes/Bohen) Contradicts #65. Cheapest new feature to compute: static per-ticker history flag.
73. ✦ **Move-style memory** ●● — the SHAPE of past runs repeats (spike-and-fade names vs
    multi-day-run names) → dictates hold time.
74. ✦ **First green day / dip-and-rip** ●● — on a former runner: gap on news, ~9:45 profit-taking
    dip, then RECLAIM of premarket high = fresh multi-day run trigger. (Bohen "TBDR")
75. ✦ **Sympathy / leader-follower** ●●● — sector leader makes an outsized catalyst move → peers
    with similar float/SI/setup run after it; enter the laggards before they move. (Bulls on Wall
    Street, Raging Bull, room lore)
76. ✦ **First-mover vs pure-sympathy split** ●● — the name with its OWN catalyst that moves FIRST
    gets the durable run; late no-news followers give weak fadeable pops.
77. ✦ **Sector-ETF alignment at the break** ●● — breakout runs if its sector ETF is simultaneously
    breaking/trending (the systematic slow version is one of the few backtested corners).
78. ✦ **CANSLIM "I" sponsorship** ●● — institutional ownership 10–60% with fund count RISING =
    breakouts follow through; >80% = demand already spent. (quarterly data; intraday proxy = block prints)

## M. Market mechanics (halts, auctions, filings — mixed feeds) — all ✦
79. **"Halted going up = resumes higher"** ●●● — LULD limit-up halt on volume + catalyst + bids
    stacked = demand the mechanism couldn't absorb; canonical chatroom tell. Same corpus admits
    post-halt overshoot cuts both ways.
80. **Halt reopening auction read** ●● — indicative match price + imbalance published during the
    5-min halt "reveal likely direction on the resume."
81. **Halt-ladder exhaustion** ●● — after 3+ same-direction halts, reversal odds rise ("sell the
    resume"); halts on declining volume = exhaustion halt.
82. **Magnet effect** ●● — price ACCELERATES toward an approaching LULD band (traders rush before
    liquidity locks). The rare tell with peer-reviewed intraday econometrics (contested: some
    studies find cooling-off instead).
83. **Band proximity warning** ● — buying 4.8% up when the band is 5% = buying into an imminent
    halt (inverse execution tell).
84. **Opening imbalance (MOO/NOII)** ●● — exchange-published buy/sell imbalance before the open
    predicts the opening move's direction; skeptics: arbed away by HFT, retail is late.
85. **MOC imbalance at 3:50** ●●● (for the close) — large buy imbalance → last-10-min push;
    closing-auction predictability has real academic support.
86. **"Can it dilute?" inverse tell** ●●● — active ATM/shelf/warrants = the company sells into
    the run = all-day fader; CLEAN structure + low float = allowed to squeeze. An entire SaaS
    category (DilutionTracker et al.) computes this one tell. Their in-house stat: 59% of
    mega-squeezes had NO dilution mechanism available.
87. **EDGAR watch: offering-into-strength** ●● — cash-poor name up huge → 424B5/8-K offering
    "statistically likely" overnight → shorts sell the close. (small-cap short craft)
88. **Mega-squeeze demand contexts** ● — given clean structure: theme move, fundamental 180,
    high SI + abnormal OTM call OI vs float, or SPAC redemption micro-float. (DilutionTracker KB)
89. **High insider ownership = effective-float shrink** ●● — locked shares make the real float
    smaller than reported → less supply → harder follow-through.
90. **PR-only vs 8-K-backed news** ●● — hype PR with no SEC filing = pump signature, fade; news
    the company also FILES on is real. (short-side craft, SEC/Bloomberg enforcement context)
91. **Second-day story / first green day close-at-highs** ●● — day-1 catalyst closing near HOD
    tends to gap and continue day 2; first red day after = reversal short.
92. **Headline timing** (folk, unsourced) — pre-open news gets auction-priced (trade the follow-
    through); mid-session headline drops make the sharpest untelegraphed runners.
93. **SSR + red-to-green** ●●● — short-sale-restricted name (−10% prior day) reclaiming prior
    close: shorts can only enter on upticks → "parabolic moves and really quick squeezes."
    Uniform phrasing across brokers/educators; mechanism-only, zero stats.
94. **Market-maker print codes (100/500/505 shares)** ●● as folklore — OTC-land claims tiny
    prints encode MM intent; dismissed as debunked even by Sykes/Scanz. Cataloged as lore.
95. **Round-number magnets** ●●● — breaks through whole/half dollars unleash clustered stops and
    continue; runners stall AT the next whole number.
96. **BTC as live driver for crypto-adjacent names** ●● — MSTR/miners only run if BTC itself is
    pushing (0.97 correlation, regime-dependent — 2026 miners decoupled on the AI pivot).
97. **Yields/DXY kill-switch** ●● — intraday 10-yr yield spike drains risk appetite and caps
    small-cap momentum ("rates are red, don't expect follow-through").
98. **Index-rebalance days** ●● — Russell recon day: scheduled record volume, adds/deletes invert
    when pre-positioning overshoots; June-end R2K seasonality has a published backtest.

## N. Market Profile / auction theory — the school built on predicting trend days — all ✦
99. **Open-Drive** ●●● (canonical in MP) — price released one way immediately at the open, NEVER
    trades back through the opening print; breaks overnight H/L on rising volume → Trend day.
    The strongest continuation open; its extreme claimed to hold all day. (Dalton)
100. **Open-Test-Drive** ●●● — opens, tests a known reference (prior day H/L, overnight H/L),
     FAILS there, reverses through the open and drives → second-most-reliable trend open.
101. **Open-Rejection-Reverse** ●●● — early move reversed back through the opening range =
     no conviction → today's breakouts DON'T run (the anti-trend tell).
102. **Open-Auction in/out of range** ●● — quiet open INSIDE prior value = rotational day; quiet
     open OUTSIDE prior range = latent trend-day flag (location carries the information).
103. **Gap rules** ●●● — "go with all gaps that don't fill right away"; no snap-back into prior
     value within 30 min = acceptance = continuation; giant gaps digest. (ShadowTrader/Dalton)
104. **Open above/below value + volume** ●● — outside value on strong volume = acceptance of new
     prices; on weak volume = falls back in.
105. **The 80% rule (inverse)** ●●● — re-entry into the value area for two 30-min periods →
     claimed 80% odds of full value traverse (breakout dead). Independent re-test knocks it to ~60%.
106. **Narrow Initial Balance → trend day** ●●● — narrow first-hour range is a cheap base that
     tips over; wide IB = day's range already set. THE quantified one: ES 2015–2025 study,
     narrow IB (<0.5× ATR) → 98.7% break out, extreme IB (>1.5×) → 33% never break at all.
107. **IB extension with 30-min CLOSE outside** ●● — poke-and-close-outside → claimed 70–75%
     continuation; poke-and-close-back-inside → look-above-and-fail, rotation to the other
     extreme. Adjacent published stats: C-period close above IB → 45.5% reach full extension
     (vs 18.8% base); shallow post-break retrace (<25% of IB) → 93.8% close in break direction;
     deep retrace (≥50%) → 24.8%.
108. **One-timeframing** ●●● — each 30-min bar holds the prior bar's low → trend-day mode
     persists until the first violation.
109. **Trend-day base rates** ● (but auditable) — only 35% of ES days close outside the IB;
     ~18–20% reach 100% IB extension; the true runner tail (300% extension) is ~1.5–2.6% of days;
     ~34% of first IB breakouts fail. The sobering denominator under all these claims.

## O. Volatility contraction & generic TA (1-min OHLCV — we have this) — all ✦
110. **TTM Squeeze** ●●● — BBs inside Keltner = compression ("red dots"); first green dot fires
     the break, momentum histogram gives direction; thrust ~4 bars, ride 8–10. Ships in
     thinkorswim → enormous retail adoption. (John Carter)
111. **Bollinger BandWidth squeeze** ●●● — BandWidth at a ~6-month low → the next band break
     starts a significant move. Bollinger's own caveat: the "head fake" (first break is often
     the wrong way).
112. **NR7 / inside-day** ●●● — narrowest range in 7 days → next-day range expansion; Crabel's
     claim: opening-range breakouts work BEST the day after an NR7. (actual 1990 tables; modern
     re-tests find the edge decayed)
113. **Raschke's trend-day preconditions** ●● — NR7/small-range clusters, wedge apex, Hook Day,
     low stat-vol, big opening gaps; live confirmation: first 30 min <10% of the day's eventual
     range, open/close at opposite extremes.
114. **ADX rising through 20–25 at the break** ●●● — sustained if ADX >25 and rising; <20 =
     likely false; >40 = too late. Boilerplate TA, threshold folklore, no stats.
115. **MACD / multi-frame momentum alignment** ●●● — take 5-min breaks only when the 30/65-min
     momentum agrees. (Elder Triple Screen, Carter)
116. **Heikin-Ashi runs** ●● — consecutive same-color HA candles without opposing wicks = intact
     trend; two counter-candles = out. (synthetic smoothing caveat noted even by fans)
117. **FOMC-day structure** ● — initial 2:00 spike reverses by close ~65% of the time (the break
     is a FADE on Fed days); the real runner window is post-press-conference. Plus "news-pending
     = non-trend day" as general MP doctrine.

## The skeptic corner (expanded)
- ~60% of breakouts fail — the base rate is against you; only ~2% of ES days are true runner days.
- On index futures, NOTHING bar-derived cleared costs in a 947-day systematic study; documented
  runner edge is about WHICH STOCK is abnormal today, not which bar pattern.
- The flagship volume-filter backtest wins with a ~17% win rate — rare runners pay for everything.
- Peer-reviewed: peak social attention = −8.5% forward returns; WSB predictability died post-GME.
- The MP school's two sacred numbers (80% rule, 70–75% IB rule) circulate with no published
  derivations; the 80% rule independently re-tests at ~60%.
- Squeeze data (SI, FTD, DIX) is stale daily-or-worse data dressed as live tells — communities
  actually use it as a setup filter, then watch price/borrow/flow for the live trigger.
- Every guru track record on offer validates the TRADER, not the SIGNAL.

## Cross-cutting patterns (what the whole field keeps re-claiming in different dialects)
1. **Location conviction:** open/break outside prior value that ISN'T immediately rejected =
   acceptance = run. (MP opens, gap rules, gap-and-go, confluence breaks — one claim, four dialects)
2. **Contraction → expansion:** NR7, VCP, TTM/BB squeeze, narrow IB, tight premarket flag —
   one claim, five dialects.
3. **One-sidedness persists:** one-timeframing, TICK 5/0, HA runs, higher-lows chains, ADX rising.
4. **Someone is paying up under time pressure:** at-ask sweeps, tape speed, lifting offers,
   borrow-fee spikes, halt ladders — the microstructure family's single underlying claim.
5. **The stock was special before the bell:** stocks-in-play RV, catalyst, float, former-runner
   history, RS line, VCP — the cross-sectional family. (The one direction with real backtests.)
