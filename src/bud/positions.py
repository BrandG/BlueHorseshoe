"""Manage open-position state for the FTMO trading envelope.

``var/state/bud/positions.json`` is the hand-maintained book for the FTMO challenge
account (no API). This helper keeps that file honest. Four commands:

  list                   — print current open positions
  add FTMO_SYMBOL        — read src/bh_briefing_ftmo_orders.json (or
                           var/state/bud/orders.json), find the order for
                           FTMO_SYMBOL, append it to positions with
                           today's date. Manual override via --entry
                           --stop --target --lots --side flags.
                           NOTE: neither order file is live any more.
                           bh_briefing_ftmo_orders.json was DELETED 2026-08-17
                           along with the briefing that wrote it, and
                           orders.json is a frozen bh_lite leftover. Both
                           lookups miss cleanly (the reader skips absent
                           files), so expect to pass the manual flags.
                           Archived: /root/archives/
                           briefing_ftmo_artifacts_2026-08-17.tar.gz
  close FTMO_SYMBOL      — remove from positions, append a record
                           to var/state/bud/positions_closed.json with close
                           timestamp + optional --close-price / --pnl
  sync                   — overwrite positions.json from the LIVE OANDA
                           account (get_open_trades). The file is
                           hand-maintained and drifts; this is the
                           authoritative reconcile. Defaults to ALL open
                           trades so the briefing's slot-math + skip set
                           reflect the real (bot+human) shared account.
                           --only-untagged keeps only manually-placed
                           trades (separate-sleeve model). --dry-run
                           previews; --yes skips the confirm prompt.

Usage:
  ./run.sh python src/bud/positions.py list
  ./run.sh python src/bud/positions.py add NZDCHF.sim
  ./run.sh python src/bud/positions.py add EURJPY.sim --entry 162.45 --stop 164.07 --target 161.64 --lots 0.06 --side sell
  ./run.sh python src/bud/positions.py close NZDCAD.sim --close-price 0.8200 --pnl +49.20
  ./run.sh python src/bud/positions.py sync --dry-run
  ./run.sh python src/bud/positions.py sync --yes
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from bh_common.paths import BUD_STATE_DIR

REPO_ROOT = Path(__file__).resolve().parents[2]  # src/bud/<this> -> repo root
BUD_DIR = REPO_ROOT / "src" / "bud"
POSITIONS_PATH = BUD_STATE_DIR / "positions.json"
CLOSED_LOG_PATH = BUD_STATE_DIR / "positions_closed.json"
BRIEFING_ORDERS_PATH = REPO_ROOT / "src" / "bh_briefing_ftmo_orders.json"
BH_LITE_ORDERS_PATH = BUD_STATE_DIR / "orders.json"
LITE_CONFIG_PATH = BUD_DIR / "config.json"


def _load_instrument_map() -> dict[str, dict]:
    """Index the envelope config's instruments by FTMO .sim symbol."""
    if not LITE_CONFIG_PATH.exists():
        return {}
    cfg = json.loads(LITE_CONFIG_PATH.read_text(encoding="utf-8"))
    return {inst["ftmo"]: inst for inst in cfg.get("instruments", [])}


def compute_risk_usd(ftmo_symbol: str, entry: float, stop: float,
                     lots: float, instrument_map: dict[str, dict] | None = None) -> float | None:
    """Forex risk: lots × pips_at_risk × dollar_per_pip_per_lot.
    Returns None if the instrument isn't in the config.
    """
    if instrument_map is None:
        instrument_map = _load_instrument_map()
    inst = instrument_map.get(ftmo_symbol)
    if inst is None:
        return None
    pip_size = float(inst.get("pip_size", 0))
    dpp = float(inst.get("dollar_per_pip_per_lot", 0))
    if pip_size <= 0 or dpp <= 0:
        return None
    risk_in_pips = abs(entry - stop) / pip_size
    return round(risk_in_pips * dpp * float(lots), 2)


# --- data-sanity guard ----------------------------------------------------
# positions.json is hand-edited (the FTMO challenge platform has no API), so it
# accumulates fat-finger mistakes. These thresholds are deliberately generous:
# the goal is to catch order-of-magnitude blunders (a +1.00 price typo, a lot
# size carried over from a different account), NOT to second-guess a legitimate
# deep drawdown. All three classes below were observed in real hand-edits.
_ENTRY_MARKET_TOL = 0.10      # entry >10% off live market -> probable typo
_LOT_OUTLIER_FACTOR = 5.0     # lots >5x the book median  -> probable wrong scale


def validate_positions(
    positions: list[dict],
    price_lookup: dict[str, float] | None = None,
) -> list[str]:
    """Return human-readable data-sanity warnings for a positions list.

    Pure and side-effect free so it is testable without network. ``price_lookup``
    maps FTMO .sim symbol -> current market mid; when supplied it enables the
    entry-vs-market check (an entry wildly off the live price is almost always a
    typo). Returns [] when the book looks clean.
    """
    warnings: list[str] = []
    price_lookup = price_lookup or {}

    # Median lot as the outlier baseline (need >=3 for it to be meaningful).
    book_lots = sorted(float(p.get("lots") or 0) for p in positions
                       if (p.get("lots") or 0) > 0)
    median_lot = book_lots[len(book_lots) // 2] if len(book_lots) >= 3 else None

    for p in positions:
        sym = p.get("ftmo_symbol", "?")
        side = str(p.get("side", "")).lower()
        entry = p.get("entry")
        stop = p.get("stop")
        target = p.get("target")
        lot = float(p.get("lots") or 0)

        # 1) basic field sanity
        if side not in ("buy", "sell"):
            warnings.append(f"{sym}: side {p.get('side')!r} is not 'buy' or 'sell'")
        if entry is None or float(entry) <= 0:
            warnings.append(f"{sym}: entry {entry!r} is missing or non-positive")
        if stop is None or float(stop) <= 0:
            warnings.append(f"{sym}: stop {stop!r} is missing or non-positive")
        if lot <= 0:
            warnings.append(f"{sym}: lots {p.get('lots')!r} is missing or non-positive")

        # 2) direction/geometry — buy: stop<entry<target ; sell: target<entry<stop
        if side in ("buy", "sell") and entry and stop and float(entry) > 0 and float(stop) > 0:
            e, s = float(entry), float(stop)
            if side == "buy" and s >= e:
                warnings.append(f"{sym}: side=buy but stop {s} is not below entry {e} — check side/levels")
            if side == "sell" and s <= e:
                warnings.append(f"{sym}: side=sell but stop {s} is not above entry {e} — check side/levels")
            if target is not None and float(target) > 0:
                t = float(target)
                if side == "buy" and t <= e:
                    warnings.append(f"{sym}: side=buy but target {t} is not above entry {e} — check side/levels")
                if side == "sell" and t >= e:
                    warnings.append(f"{sym}: side=sell but target {t} is not below entry {e} — check side/levels")

        # 3) entry vs live market (catches the +1.0 / order-of-magnitude typo)
        mkt = price_lookup.get(sym)
        if mkt and entry and float(entry) > 0 and float(mkt) > 0:
            rel = abs(float(entry) / float(mkt) - 1.0)
            if rel > _ENTRY_MARKET_TOL:
                warnings.append(
                    f"{sym}: entry {entry} is {rel*100:.0f}% off the current "
                    f"market (~{float(mkt):.5g}) — likely a typo")

        # 4) lot outlier vs the rest of the book (catches wrong-account scale)
        if median_lot and lot > _LOT_OUTLIER_FACTOR * median_lot:
            warnings.append(
                f"{sym}: lots {lot} is {lot/median_lot:.0f}x the book median "
                f"({median_lot}) — leftover from another account/scale?")

    return warnings


def _ftmo_to_oanda(sym: str) -> str:
    """USDJPY.sim -> USD_JPY (local copy; briefing_ftmo deleted 2026-08-17)."""
    base = sym.replace(".sim", "")
    return f"{base[:3]}_{base[3:]}" if len(base) == 6 else base


def fetch_market_prices(positions: list[dict]) -> dict[str, float]:
    """Best-effort live mid per FTMO symbol via OANDA. Returns {} (never raises)
    if the API is unreachable — the entry-vs-market check is then simply skipped.
    """
    syms = {_ftmo_to_oanda(p["ftmo_symbol"]): p["ftmo_symbol"]
            for p in positions if p.get("ftmo_symbol")}
    if not syms:
        return {}
    try:
        from bh_ftmo.trading.oanda_trader import OandaTrader, OandaTraderConfig
        cfg = OandaTraderConfig.from_env()
        with OandaTrader(cfg) as trader:
            quotes = trader.get_pricing(list(syms))
    except Exception as exc:  # noqa: BLE001 — pricing is best-effort
        print(f"  (live pricing unavailable; skipping entry-vs-market check: {exc})",
              file=sys.stderr)
        return {}
    return {syms[i]: (q["bid"] + q["ask"]) / 2.0
            for i, q in quotes.items() if i in syms}


def _backheal_positions(positions: list[dict]) -> tuple[list[dict], bool]:
    """Fill in risk_usd for any position missing it (or with risk_usd=0).
    Returns (positions, changed) so callers can write back when changed.
    """
    inst_map = _load_instrument_map()
    changed = False
    for p in positions:
        if p.get("risk_usd"):
            continue
        risk = compute_risk_usd(
            p.get("ftmo_symbol", ""),
            float(p["entry"]), float(p["stop"]), float(p["lots"]),
            instrument_map=inst_map,
        )
        if risk is not None:
            p["risk_usd"] = risk
            changed = True
    return positions, changed


def load_positions() -> list[dict]:
    if not POSITIONS_PATH.exists():
        return []
    raw = POSITIONS_PATH.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    positions = json.loads(raw)
    positions, changed = _backheal_positions(positions)
    if changed:
        save_positions(positions)
    return positions


def save_positions(positions: list[dict]) -> None:
    # Write-then-rename so a concurrent reader (e.g. the H4 briefing cron) never
    # catches a truncated/empty file mid-write — it sees either the old complete
    # state or the new one. rename() is atomic on the same filesystem.
    tmp = POSITIONS_PATH.parent / (POSITIONS_PATH.name + ".tmp")
    tmp.write_text(json.dumps(positions, indent=2) + "\n", encoding="utf-8")
    tmp.replace(POSITIONS_PATH)


def append_closed(record: dict) -> None:
    log = []
    if CLOSED_LOG_PATH.exists():
        raw = CLOSED_LOG_PATH.read_text(encoding="utf-8").strip()
        if raw:
            log = json.loads(raw)
    log.append(record)
    CLOSED_LOG_PATH.write_text(
        json.dumps(log, indent=2) + "\n", encoding="utf-8")


def cmd_list(_args: argparse.Namespace) -> int:
    positions = load_positions()
    if not positions:
        print("(no open positions)")
        return 0
    total_risk = sum(float(p.get("risk_usd", 0)) for p in positions)
    print(f"Open positions ({len(positions)}, total risk ${total_risk:.2f}):")
    print(f"  {'FTMO Symbol':<14} {'Side':<5} {'Lots':>6}  "
          f"{'Entry':>9}  {'Stop':>9}  {'Target':>9}  {'Risk$':>8}  {'Opened':<12}")
    for p in positions:
        print(f"  {p['ftmo_symbol']:<14} {p['side']:<5} {p['lots']:>6}  "
              f"{p['entry']:>9}  {p['stop']:>9}  {p.get('target', '—'):>9}  "
              f"${p.get('risk_usd', 0):>6.2f}  {p.get('opened', '?'):<12}")
    return 0


def _find_in_orders(ftmo_symbol: str) -> dict | None:
    """Search bh_briefing_ftmo_orders.json first, then var/state/bud/orders.json."""
    for path in (BRIEFING_ORDERS_PATH, BH_LITE_ORDERS_PATH):
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        orders = data.get("orders") if isinstance(data, dict) else None
        if not isinstance(orders, list):
            continue
        for order in orders:
            if order.get("ftmo_symbol") == ftmo_symbol:
                return {**order, "_source": str(path.name)}
    return None


def cmd_add(args: argparse.Namespace) -> int:
    positions = load_positions()
    if any(p.get("ftmo_symbol") == args.ftmo_symbol for p in positions):
        print(f"ERROR: {args.ftmo_symbol} already in positions. "
              f"Use 'close' first if reopening.", file=sys.stderr)
        return 2

    # Try to pull from a generated orders.json unless fully manual flags given
    manual = all(v is not None for v in
                 (args.side, args.entry, args.stop, args.lots))
    if manual:
        source = "manual flags"
        side = args.side
        entry = args.entry
        stop = args.stop
        target = args.target if args.target is not None else None
        lots = args.lots
        strategy = args.strategy
        risk_usd = compute_risk_usd(args.ftmo_symbol, entry, stop, lots)
        if risk_usd is None:
            print(f"WARN: no instrument config for {args.ftmo_symbol} — "
                  f"risk_usd will be blank. Add it to src/bud/config.json "
                  f"or pass --side/--entry/--stop/--lots after editing config.",
                  file=sys.stderr)
    else:
        found = _find_in_orders(args.ftmo_symbol)
        if found is None:
            print(f"ERROR: no order for {args.ftmo_symbol} found in "
                  f"{BRIEFING_ORDERS_PATH.name} or {BH_LITE_ORDERS_PATH.name}. "
                  f"Provide --side --entry --stop --lots to add manually.",
                  file=sys.stderr)
            return 3
        source = found["_source"]
        side = args.side or found.get("side")
        entry = args.entry if args.entry is not None else found.get("entry")
        stop = args.stop if args.stop is not None else found.get("stop")
        target = args.target if args.target is not None else found.get("target")
        lots = args.lots if args.lots is not None else found.get("lots")
        strategy = args.strategy or found.get("strategy")
        risk_usd = found.get("risk_usd")

    if any(v is None for v in (side, entry, stop, lots)):
        print(f"ERROR: incomplete fields after merge "
              f"(side={side}, entry={entry}, stop={stop}, lots={lots})",
              file=sys.stderr)
        return 4

    today = args.opened or date.today().isoformat()
    new_position = {
        "ftmo_symbol": args.ftmo_symbol,
        "side": side,
        "entry": float(entry),
        "stop": float(stop),
        "target": float(target) if target is not None else None,
        "lots": float(lots),
        "risk_usd": float(risk_usd) if risk_usd is not None else None,
        "opened": today,
    }
    if strategy:
        new_position["strategy"] = strategy
    # Drop Nones for cleanliness
    new_position = {k: v for k, v in new_position.items() if v is not None}
    positions.append(new_position)
    save_positions(positions)
    print(f"Added {args.ftmo_symbol} (source: {source}):")
    for k, v in new_position.items():
        print(f"  {k}: {v}")
    return 0


def cmd_close(args: argparse.Namespace) -> int:
    positions = load_positions()
    match = next((p for p in positions
                  if p.get("ftmo_symbol") == args.ftmo_symbol), None)
    if match is None:
        print(f"ERROR: {args.ftmo_symbol} not in positions.", file=sys.stderr)
        return 2
    positions = [p for p in positions if p is not match]
    save_positions(positions)

    closed_record = {
        **match,
        "closed_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "close_price": args.close_price,
        "pnl_usd": args.pnl,
        "note": args.note,
    }
    closed_record = {k: v for k, v in closed_record.items() if v is not None}
    append_closed(closed_record)
    print(f"Closed {args.ftmo_symbol}. Remaining open positions: {len(positions)}")
    if args.pnl is not None:
        print(f"  Realized P&L: ${args.pnl:+.2f}")
    if args.close_price is not None:
        print(f"  Close price: {args.close_price}")
    print(f"  Archived to {CLOSED_LOG_PATH.name}")
    return 0


# OANDA forex: one standard lot = 100,000 base-currency units. positions.json
# stores size in lots; live trades report signed base units in `currentUnits`.
UNITS_PER_LOT = 100_000


def _trade_to_position(trade: dict) -> dict | None:
    """Map one OANDA open trade to a positions.json entry.

    Returns None for a trade with no instrument or zero units. Does the
    EUR_USD -> EURUSD.sim transform locally; this used to mirror
    ``bud.briefing_ftmo.oanda_to_ftmo``, which was deleted 2026-08-17.
    ``bud.size`` carries an equivalent for its own symbol handling.
    """
    instrument = trade.get("instrument")
    try:
        units = int(float(trade.get("currentUnits", 0) or 0))
    except (TypeError, ValueError):
        units = 0
    if not instrument or units == 0:
        return None
    pos: dict = {
        "ftmo_symbol": instrument.replace("_", "") + ".sim",
        "side": "buy" if units > 0 else "sell",
        "lots": round(abs(units) / UNITS_PER_LOT, 2),
        "opened": (trade.get("openTime") or "")[:10] or None,
        # Tag distinguishes bot-placed (e.g. "v2:macd:long:...") from manual.
        "source": (trade.get("clientExtensions") or {}).get("tag") or "manual",
    }
    entry = trade.get("price")
    stop = (trade.get("stopLossOrder") or {}).get("price")
    target = (trade.get("takeProfitOrder") or {}).get("price")
    if entry is not None:
        pos["entry"] = float(entry)
    if stop is not None:
        pos["stop"] = float(stop)
    if target is not None:
        pos["target"] = float(target)
    return {k: v for k, v in pos.items() if v is not None}


def _trades_to_positions(trades: list[dict], *, only_untagged: bool) -> list[dict]:
    """Collapse OANDA open trades into one positions.json entry per symbol.

    OANDA nets by instrument, so normally one trade per symbol; if a symbol has
    several same-side trades we sum lots and keep the first trade's levels,
    flagging ``multi_trade`` so the aggregation is auditable.
    """
    by_symbol: dict[str, dict] = {}
    for trade in trades:
        pos = _trade_to_position(trade)
        if pos is None:
            continue
        if only_untagged and pos["source"] != "manual":
            continue
        sym = pos["ftmo_symbol"]
        if sym in by_symbol:
            existing = by_symbol[sym]
            existing["lots"] = round(existing["lots"] + pos["lots"], 2)
            existing["multi_trade"] = True
        else:
            by_symbol[sym] = pos

    # Fill risk_usd up front so the synced file is complete — the briefing's
    # daily-risk accounting reads this field, and its loader does not back-heal.
    # Computed on the final (post-aggregation) lots. Left absent if the
    # instrument isn't in the envelope config or the geometry is degenerate.
    inst_map = _load_instrument_map()
    for pos in by_symbol.values():
        if "entry" in pos and "stop" in pos:
            risk = compute_risk_usd(pos["ftmo_symbol"], pos["entry"], pos["stop"],
                                    pos["lots"], instrument_map=inst_map)
            if risk is not None:
                pos["risk_usd"] = risk
    return sorted(by_symbol.values(), key=lambda p: p["ftmo_symbol"])


def cmd_sync(args: argparse.Namespace) -> int:
    try:
        from bh_ftmo.trading.oanda_trader import (
            OandaTrader,
            OandaTraderConfig,
            OandaTraderError,
        )
    except ImportError as exc:  # pragma: no cover - env-dependent
        print(f"ERROR: OANDA trader unavailable: {exc}", file=sys.stderr)
        return 2

    try:
        cfg = OandaTraderConfig.from_env()
        with OandaTrader(cfg) as trader:
            trades = trader.get_open_trades()
    except OandaTraderError as exc:
        print(f"ERROR: could not reach OANDA: {exc}", file=sys.stderr)
        return 2

    live = _trades_to_positions(trades, only_untagged=args.only_untagged)
    current = load_positions()
    cur_syms = {p["ftmo_symbol"] for p in current}
    new_syms = {p["ftmo_symbol"] for p in live}

    scope = " [--only-untagged: manual trades only]" if args.only_untagged else ""
    print(f"OANDA account {cfg.account_id}: {len(trades)} open trade(s) "
          f"→ {len(live)} position(s){scope}")
    if live:
        print(f"  {'FTMO Symbol':<14} {'Side':<5} {'Lots':>6}  {'Entry':>10}  "
              f"{'Stop':>10}  {'Target':>10}  {'Opened':<10}  Source")
        for p in live:
            flag = "  ⚠multi" if p.get("multi_trade") else ""
            print(f"  {p['ftmo_symbol']:<14} {p['side']:<5} {p['lots']:>6}  "
                  f"{p.get('entry', '—'):>10}  {p.get('stop', '—'):>10}  "
                  f"{p.get('target', '—'):>10}  {p.get('opened', '?'):<10}  "
                  f"{p.get('source', '?')}{flag}")

    added = sorted(new_syms - cur_syms)
    removed = sorted(cur_syms - new_syms)
    print(f"\nDiff vs current file ({len(current)} → {len(live)}):")
    for s in added:
        print(f"  + {s}  (live, missing from file)")
    for s in removed:
        print(f"  - {s}  (in file, NOT live — stale)")
    if not added and not removed:
        print("  (same symbol set; levels/lots may still differ)")

    if args.dry_run:
        print("\ndry-run: positions.json NOT modified.")
        return 0
    if not args.yes:
        if not sys.stdin.isatty():
            print("ERROR: not a TTY; pass --yes to overwrite non-interactively.",
                  file=sys.stderr)
            return 2
        resp = input(f"\nOverwrite positions.json ({len(current)} → {len(live)})? [y/N] ")
        if resp.strip().lower() not in ("y", "yes"):
            print("aborted.")
            return 1

    save_positions(live)
    print(f"Wrote {len(live)} position(s) to {POSITIONS_PATH.name}.")
    return 0


def cmd_validate(_args: argparse.Namespace) -> int:
    """Check positions.json for fat-finger data errors. Exit 1 if any found."""
    positions = load_positions()
    if not positions:
        print("positions.json is empty — nothing to validate.")
        return 0
    prices = fetch_market_prices(positions)
    warnings = validate_positions(positions, price_lookup=prices)
    if not warnings:
        scope = "entry-vs-market included" if prices else "entry-vs-market SKIPPED (no live prices)"
        print(f"OK — {len(positions)} position(s), no data-sanity warnings ({scope}).")
        return 0
    print(f"⚠ {len(warnings)} warning(s) across {len(positions)} position(s):")
    for w in warnings:
        print(f"  - {w}")
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Manage var/state/bud/positions.json (shared FTMO trading envelope)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="show open positions")
    sub.add_parser("validate", help="check positions.json for fat-finger data errors")

    p_add = sub.add_parser("add", help="add a position (from latest orders.json or manual)")
    p_add.add_argument("ftmo_symbol")
    p_add.add_argument("--side", choices=("buy", "sell"))
    p_add.add_argument("--entry", type=float)
    p_add.add_argument("--stop", type=float)
    p_add.add_argument("--target", type=float)
    p_add.add_argument("--lots", type=float)
    p_add.add_argument("--strategy")
    p_add.add_argument("--opened", help="YYYY-MM-DD (default: today)")

    p_close = sub.add_parser("close", help="close a position (archive to closed log)")
    p_close.add_argument("ftmo_symbol")
    p_close.add_argument("--close-price", type=float)
    p_close.add_argument("--pnl", type=float, help="realized P&L in USD")
    p_close.add_argument("--note")

    p_sync = sub.add_parser(
        "sync", help="overwrite positions.json from live OANDA open trades")
    p_sync.add_argument("--only-untagged", action="store_true",
                        help="keep only manually-placed trades (exclude bot-tagged)")
    p_sync.add_argument("--dry-run", action="store_true",
                        help="show the diff but do not write")
    p_sync.add_argument("--yes", action="store_true",
                        help="skip the confirmation prompt")

    args = parser.parse_args(argv)
    if getattr(args, "ftmo_symbol", None) and "." not in args.ftmo_symbol:
        args.ftmo_symbol = f"{args.ftmo_symbol}.sim"
    if args.cmd == "list":
        return cmd_list(args)
    if args.cmd == "validate":
        return cmd_validate(args)
    if args.cmd == "add":
        return cmd_add(args)
    if args.cmd == "close":
        return cmd_close(args)
    if args.cmd == "sync":
        return cmd_sync(args)
    parser.error(f"unknown cmd {args.cmd}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
