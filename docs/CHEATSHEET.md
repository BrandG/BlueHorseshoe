# BlueHorseshoe Cheat Sheet

Operator quick-reference for the common-path controls. This is the "what knob do I turn"
sheet — not exhaustive. For the full map see [`PROJECTS.md`](PROJECTS.md); for the deep
runbook see [`SUBSYSTEMS_GUIDE.md`](SUBSYSTEMS_GUIDE.md).

The repo is the **equities engine** (`src/main.py` + `bluehorseshoe/`, US equities via
IBKR) and the **FX research** package (`bh_ftmo/`, OANDA). The swing manager and the FTMO
live tools were removed 2026-12-11 (see [`PROJECTS.md`](PROJECTS.md)).

Everything runs through the venv wrapper: `./run.sh python src/main.py <flag>`.

---

## Equities engine

### Daily driver — `./run.sh python src/main.py <flag>`

| Flag | Common args | What it does |
|---|---|---|
| `-u` | `--symbols A,B`, `--all`, `--refresh-overviews` | Update recent OHLCV (fast path, ~100 bars) |
| `-b` | `--resume`, `--limit N`, `--symbols A,B`, `--deep` | Full historical backfill (slow; needed for SPY/QQQ 200+ days) |
| `-p` | `[DATE]`, `--symbols A,B`, **`--no-paper`** | Predict candidates → report → (if enabled) submit paper brackets. `--no-paper` blocks execution for this run regardless of `.env`. |
| `--execute-open` | `[DATE]` | Fire staged fill-anchored orders (pairs with `FILL_ANCHORED_EXECUTION`) |
| `-r` | `[DATE]` | Regenerate HTML report from saved scores (no rescoring) |
| `-t` | `DATE --end --interval --strategy baseline\|mean_reversion --hold --target --stop --trailing --split` | Backtest (single date or range) |
| `-s` | `--live`, `--refresh-token` | Portfolio snapshot (paper; `--live` hits real acct, `--refresh-token` does 2FA) |
| `-q SYM…` / `-m` / `-i SYM E S T` | — | Live quote / watchlist monitor loop / intraday level check |
| `--journal-*` | `review`, `weekly`, `reconcile`, `import-ibkr`, `import-csv`, `log-ideas` | Trade-journal operations |

> `-o` (weight optimizer) is **retired** — the additive scorer has no validated selection
> edge, so weight tuning polishes noise. `-w`/`-f`/`-g` (weight/forward/impact analysis) exist
> but are research-only.

### Execution controls — `.env` (the knobs that move money)

| Var | Default | Effect |
|---|---|---|
| **`PAPER_TRADING_ENABLED`** | `false` | Global on/off for auto-execution during `-p` |
| **`PAPER_TOTAL_INVESTMENT`** | `10000` | Capital deployed across positions |
| **`PAPER_MAX_POSITIONS`** | `10` | "At most N on the book" cap (not N per run) |
| **`IBKR_READ_ONLY`** | `yes` | Set to `not` to allow order placement; anything else refuses mutations |
| `PAPER_CONVICTION_SIZING` | `true` | Edge-weight sizing vs flat equal-weight |
| `PAPER_MAX_POSITION_MULT` | `2.5` | Cap on conviction multiple of base size |
| `PAPER_SLOTS_DEEP_OVERSOLD` | `0` | Reserved slots for the deep-oversold sleeve |
| `PAPER_FRACTIONAL_SHARES` | `false` | Fractional orders (currently blocked by IBKR Error 10243) |
| `DEEP_OVERSOLD_NONBULL_GATE` | `false` | Block deep-oversold signals outside bullish regimes |
| `DEEP_OVERSOLD_SOLVENCY_FILTER` | `false` | Altman-Z″ solvency filter on deep-oversold |
| `HOLIDAY_MODE` | `false` | Skip trading on US market holidays |
| `IBKR_HOST` / `IBKR_PORT` / `IBKR_CLIENT_ID` | `127.0.0.1` / `4004` / `1` | Gateway target |
| `ALPHAVANTAGE_KEY` / `ALPHAVANTAGE_CPS` | — / `2` | Market data key + rate limit |
| `MONGO_URI` / `MONGO_DB` / `DUCKDB_PATH` | local / `bluehorseshoe` / host-specific | Storage |

### Tuning files (edit with research backing only)

- `src/weights.json` — indicator multipliers; `0.0` disables an indicator.
- `src/bluehorseshoe/core/constants.py` — price filters (`MIN/MAX_STOCK_PRICE` $5–$500),
  liquidity floor (`MIN_DOLLAR_VOLUME` $5M), the validated `DEEP_OVERSOLD_*` sleeve params,
  `SIGNAL_STRENGTH_THRESHOLDS`, `ENTRY_DISCOUNT_BY_SIGNAL`.

### Kill switches

`touch` a sentinel file at repo root to halt without editing cron:
- `.bh_swing_pause_management` — pauses the paper trader's broker mutations
- `.score_backfill_pause` — pauses the background score backfill

### Service / API / cron

- **systemd:** `systemctl {start|stop|restart} bluehorseshoe-api` (port 8001)
- **API:** `POST /api/v1/{pipeline/run, predict}` · `GET /api/v1/{tasks/{id}, reports[/{date}[/email]], arcade/{date}, quote/{symbol}, health}`
- **cron:** daily pipeline (Tue–Sat 01:00 UTC) · IBGW watchdog (5-min) · log rotation (03:30 UTC)

---

## FX research (`bh_ftmo`)

Data and research only; nothing here places orders.

```bash
./run.sh python -m bh_ftmo.data.incremental_update                 # 4h fetch (cron, :05 past 01/05/09/13/17/21 UTC)
./run.sh python -m bh_ftmo.data.backfill --years 10 [--symbols --granularities --dry-run]   # resumable
./run.sh python -m bh_ftmo.predict --equity 10000 [--no-email --symbols --strategies]       # manual signals
```

| Var | Effect |
|---|---|
| `OANDA_API_TOKEN` / `OANDA_ACCOUNT_ID` | OANDA creds; `OANDA_ENV` / `OANDA_BASE` select demo vs live endpoint |
| `BH_FTMO_FX_DB` | Override FxStore path (default `data/fx_4h.duckdb`) |

Config: `src/bh_ftmo_config.json` (FTMO ruleset, 40-pair universe, pip sizing) and
`src/bh_ftmo_weights.json` (scoring weights). Log: `var/logs/bh_ftmo_incremental.log`.
