"""Opening-range BREAKOUT strategy core (the mirror of opening_range_fade_v1).

Setup, per session:
  - Opening range = the FIRST 5-min bar: H5/L5 = high/low over the 09:30-09:34 one-min bars.
  - Direction = the first 1-min bar in the trading window (09:35-11:00) that CLOSES outside
    [L5, H5]. Close > H5 -> long breakout; close < L5 -> short breakdown. One setup/session.

Two entry versions:
  - A (immediate): enter at the close of that first breakout bar.
  - B (retest):    after the breakout, wait for the first later 1-min bar entirely beyond the
    level (low > H5 for a long / high < L5 for a short = a clean lift-off), then a LIMIT at the
    level (H5 long / L5 short). Fills only if price retests the level; else NEVER_FILLED.

Exit (both versions): ATR-chandelier trailing stop, k=2.0, no fixed target -- a runner.
  ATR is an INTRADAY 1-min ATR (Wilder, warmup-adaptive) frozen at entry, because a same-day
  09:35 entry has no knowable intraday 5-min/daily ATR yet, and 2x a *daily* ATR is so wide the
  trail never fires within 85 minutes. Initial stop = entry -/+ k*ATR; the stop ratchets with the
  running peak and never loosens. If unstopped by 11:00, exit at the 11:00 close (TIMEOUT).

Units are PRICE POINTS of the contract; run.py multiplies by the CME $-per-point.
Intrabar the stop is checked against the bar's low/high BEFORE the peak updates (pessimistic).
"""

OPEN_START, OPEN_END = "09:30:00", "09:34:00"    # the first 5-min bar (5 one-min bars)
SIM_START,  SIM_END  = "09:35:00", "11:00:00"    # breakout scan + trading window
ATR_WIN = 14                                      # 1-min ATR lookback (Wilder), warmup-adaptive
ATR_MIN_BARS = 3                                  # need at least this many TRs to size a stop
K = 2.0                                           # chandelier multiple (matches live RangeSupport)


def _atr_series(bars):
    """Wilder ATR over the ordered 1-min bars. atr[i] uses TRs through bar i (>=ATR_MIN_BARS
    true ranges, capped at ATR_WIN warmup), else None. bars: [(hm,o,h,l,c)]."""
    out = [None] * len(bars)
    atr = None
    trs = []
    prev_c = None
    for i, (_hm, _o, h, l, c) in enumerate(bars):
        tr = (h - l) if prev_c is None else max(h - l, abs(h - prev_c), abs(l - prev_c))
        trs.append(tr)
        if atr is None:
            if len(trs) >= ATR_MIN_BARS:
                atr = sum(trs[-ATR_WIN:]) / len(trs[-ATR_WIN:])
        else:
            atr = (atr * (ATR_WIN - 1) + tr) / ATR_WIN
        out[i] = atr
        prev_c = c
    return out


def build_setup(bars):
    """bars: sorted [(hm,o,h,l,c)] for one session, hm <= SIM_END. Returns a setup or None."""
    opening = [b for b in bars if OPEN_START <= b[0] <= OPEN_END]
    if len(opening) < 5:
        return None                               # need the full first 5-min bar
    H5 = max(b[2] for b in opening)
    L5 = min(b[3] for b in opening)
    if H5 <= L5:
        return None
    ordered = [b for b in bars if OPEN_START <= b[0] <= SIM_END]
    ordered.sort()
    sim_from = next((i for i, b in enumerate(ordered) if b[0] >= SIM_START), None)
    if sim_from is None:
        return None
    return dict(H5=H5, L5=L5, R=H5 - L5, ordered=ordered, sim_from=sim_from,
                atr=_atr_series(ordered))


def _breakout(s):
    """First sim bar ENTIRELY beyond a first-5 line (the whole bar clears the line):
    low > H5 -> LONG breakout, high < L5 -> SHORT breakout. Returns (idx, side) or (None, None)."""
    for i in range(s["sim_from"], len(s["ordered"])):
        _hm, _o, h, l, _c = s["ordered"][i]
        if l > s["H5"]:
            return i, "LONG"
        if h < s["L5"]:
            return i, "SHORT"
    return None, None


def _retest_fill(s, bo_idx, side):
    """First bar after the breakout that retests the line (price returns to it). Fills at the
    line (first-5 high for a long, first-5 low for a short). Returns (fill_idx, level) or (None, level)."""
    level = s["H5"] if side == "LONG" else s["L5"]
    for m in range(bo_idx + 1, len(s["ordered"])):
        _hm, _o, h, l, _c = s["ordered"][m]
        if (side == "LONG" and l <= level) or (side == "SHORT" and h >= level):
            return m, level
    return None, level


def _manage(s, e_idx, entry, side, atr, k):
    """Chandelier from entry bar e_idx (management starts at e_idx+1). Returns (pnl_pts, reason)."""
    stop = entry - k * atr if side == "LONG" else entry + k * atr
    peak = entry
    ordered = s["ordered"]
    for i in range(e_idx + 1, len(ordered)):
        _hm, _o, h, l, c = ordered[i]
        if side == "LONG":
            if l <= stop:
                return stop - entry, "TRAIL"
            peak = max(peak, h)
            stop = max(stop, peak - k * atr)
        else:
            if h >= stop:
                return entry - stop, "TRAIL"
            peak = min(peak, l)
            stop = min(stop, peak + k * atr)
    exitp = ordered[-1][4]
    pnl = (exitp - entry) if side == "LONG" else (entry - exitp)
    return pnl, "TIMEOUT"


def trace(s, version="A", k=K):
    """Like simulate() but records the full path for charting. Returns a dict with entry/exit
    indices+prices, side, exit reason, pnl (price points), and the stepped trailing-stop path
    [(bar_idx, stop_price)]. status in {filled, never_filled, no_atr}."""
    bo_idx, side = _breakout(s)
    ordered = s["ordered"]
    if bo_idx is None:
        return dict(status="never_filled", side=None)
    if version == "A":
        e_idx, entry = bo_idx, ordered[bo_idx][4]
    else:
        fill, level = _retest_fill(s, bo_idx, side)
        if fill is None:
            return dict(status="never_filled", side=side, bo_idx=bo_idx)
        e_idx, entry = fill, level
    atr = s["atr"][e_idx]
    if not atr or atr <= 0:
        return dict(status="no_atr", side=side, bo_idx=bo_idx)
    stop = entry - k * atr if side == "LONG" else entry + k * atr
    peak = entry
    path = [(e_idx, stop)]
    exit_idx, exit_price, reason = len(ordered) - 1, ordered[-1][4], "TIMEOUT"
    for i in range(e_idx + 1, len(ordered)):
        _hm, _o, h, l, _c = ordered[i]
        if side == "LONG":
            if l <= stop:
                exit_idx, exit_price, reason = i, stop, "TRAIL"; break
            peak = max(peak, h); stop = max(stop, peak - k * atr)
        else:
            if h >= stop:
                exit_idx, exit_price, reason = i, stop, "TRAIL"; break
            peak = min(peak, l); stop = min(stop, peak + k * atr)
        path.append((i, stop))
    pnl = (exit_price - entry) if side == "LONG" else (entry - exit_price)
    return dict(status="filled", side=side, bo_idx=bo_idx,
                entry_idx=e_idx, entry=entry, exit_idx=exit_idx, exit_price=exit_price,
                reason=reason, pnl=pnl, path=path)


def simulate(s, version="A", k=K):
    """Returns (outcome, pnl_pts, reason, side). outcome in {WIN, LOSS, NEVER_FILLED, NO_ATR}.
    reason in {TRAIL, TIMEOUT, ''}. pnl in contract price points (None when not filled)."""
    bo_idx, side = _breakout(s)
    if bo_idx is None:
        return "NEVER_FILLED", None, "", None
    ordered = s["ordered"]

    if version == "A":
        e_idx = bo_idx
        entry = ordered[bo_idx][4]                # enter immediately at the breakout bar's close
    else:                                         # version B: wait for the retest, fill at the line
        fill, level = _retest_fill(s, bo_idx, side)
        if fill is None:
            return "NEVER_FILLED", None, "", side
        e_idx, entry = fill, level

    atr = s["atr"][e_idx]
    if not atr or atr <= 0:
        return "NO_ATR", None, "", side
    pnl, reason = _manage(s, e_idx, entry, side, atr, k)
    return ("WIN" if pnl > 0 else "LOSS"), pnl, reason, side
