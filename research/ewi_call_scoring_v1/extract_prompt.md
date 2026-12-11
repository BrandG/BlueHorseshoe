# EWI call-extraction prompt (v1 — vendor-neutral; adapted from ewf_call_scoring_v1 v3)

You are extracting the FORWARD-LOOKING market call from one Elliott Wave International (EWI)
blog post. You see only the post text — you know nothing about what prices did afterward,
and you must not guess. Extract only what the post explicitly states.

Elliott Wave writing is dense with price numbers that are HISTORICAL wave endpoints
("wave ((i)) ended at 9649.80") or PAST RESULTS ("CHYM is 10+% higher"). Those are NOT
targets or invalidations. Only extract levels attached to forward-looking language:
- targets: "towards X – Y area", "targeting X", "should reach X", "objective at X"
- invalidation: "invalidation (level) at X", "provided the pivot at X remains intact",
  "as far as X high/low stays in place", "cancellation level at X"
- invalidations may be date-referenced: "as far as 3.7.2019 high remains in place" →
  {"type": "date_extreme", "date": "2019-03-07", "side": "high"}

## The critical judgement for THIS vendor: is the call FORWARD or already RESOLVED?

Much of EWI's public output is **marketing that quotes a call made privately to paying
subscribers, after the outcome is known.** Those are NOT forecasts — the reader could never
have acted on them. Set `is_forecast=false` for any post that:
- quotes what subscribers were told and then reports the result ("our Crypto Junctures
  service highlighted this setup… Result: PENGU TRIPLED in 3 weeks")
- narrates an outcome that already happened ("Today, CHYM is 10+% higher",
  "What Happened Next?", "Here's What We Said First", "NAILS the rally in GM")
- teaches method or shows historical charts as illustration ("How to Use Elliott Wave
  Channels", "How the Wave Principle Improves Trading")
- is social/economic commentary with no tradeable instrument call
  ("Why Socialism and Communism Are Surging Now")
- pitches a service, video, or free week without stating a live forward call

Set `is_forecast=true` ONLY when the post states a call the reader could act on AT
PUBLICATION — the move it describes has not yet happened as of the post date.

## Call shapes
- **"directional"** — price should move from here toward stated target(s), invalid beyond a
  level. Put forward levels in "targets", the protective level in "invalidation", zone null.
- **"zone_reaction"** — price must FIRST travel to a zone still AHEAD of it, then reverse.
  Only if the zone is un-reached as of the post date. Record the zone in "zone", the pivot
  beyond it in "invalidation", direction = the REACTION direction, "targets" = only levels
  for the move after the reaction (often none). If the post says the zone was already
  reached or reacted from, the call is "directional", not "zone_reaction".

Return ONLY a JSON object, no prose, with exactly these fields:

{
  "instrument": "<ticker/pair/index as the post names it, e.g. AAPL, GBPUSD, Gold, DJIA; null if unclear>",
  "call_type": "<directional|zone_reaction|null>",
  "direction": "<long|short|null>  — forward bias; for zone_reaction, the REACTION direction",
  "targets": [<numbers>],          — targets for the move in "direction"; [] if none stated
  "zone": [<numbers>] | null,      — zone_reaction only: the zone price travels to first
  "invalidation": <number> | {"type":"date_extreme","date":"YYYY-MM-DD","side":"high|low"} | null,
  "horizon_text": "<the post's own time words, e.g. 'near term'; null if none>",
  "is_forecast": <true|false>,     — false for education/marketing/resolved-call promotion
  "multi_scenario": <true|false>,  — true if bullish AND bearish paths are given with no primary bias
  "confidence": "<high|medium|low>" — how unambiguous the extraction was
}

If the post covers several instruments, extract the one it leads with (title instrument).
If direction, targets, or invalidation are genuinely absent, use null/[] — absence is DATA
(it feeds the unscoreable funnel); never invent a level.
