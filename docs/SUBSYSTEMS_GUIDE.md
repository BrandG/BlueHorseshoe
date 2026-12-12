# BlueHorseshoe Subsystems Guide

> **2026-12-11:** the swing manager (`bh_swing`, `gordon`), the FTMO live tools
> (`bud`: auto traders, briefing, sizing, flatten, status) and the long-retired
> `bh_lite` sections were removed from this guide along with the code. See
> [`PROJECTS.md`](PROJECTS.md) for what remains and how to recover the rest.

This guide explains what each subsystem does, how it works, and how to run it.

| Sub-project | Asset class | Automation | Status |
|---|---|---|---|
| Equity predictor | US equities | Data + signal generation | Production (data-only since 2026-08-07) |
| FX research (`bh_ftmo`) | Forex (OANDA H4) | Data download on cron; research manual | Active |

---

## 1. Original BH Equity Predictor

### What it does

The original CLI in `src/main.py` is the research and signal-generation backbone of BlueHorseshoe. It:

- Ingests OHLCV from Alpha Vantage into DuckDB (`data/ohlcv.duckdb`)
- Calculates 40+ technical indicators across momentum, trend, volume, moving averages, candlestick patterns, and pivots
- Scores ~11,000 NASDAQ stocks against two strategies — **Baseline (trend-following)** and **Mean Reversion**
- Adds ML overlays for win-probability and dynamic stop-loss
- Generates an HTML report with the top trading candidates
- Backtests strategies and optimizes indicator weights

### How it works

1. **Data ingestion** (`-u`, `-b`) — fetches OHLCV from Alpha Vantage, rate-limited by `ALPHAVANTAGE_CPS`, stored in DuckDB.
2. **Prediction** (`-p`) — for each symbol: filters by price ($5–$500) and volume (>100k avg), scores against both strategies, applies ML models, filters by risk/reward, saves scores to MongoDB.
3. **Reporting** — generates `var/reports/full_report_YYYY-MM-DD.html` with top 50 candidates.
4. **Optional paper trading** — if `PAPER_TRADING_ENABLED=true`, submits bracket orders to IBKR for the top N candidates (this hook is what BH Swing automation extends).

### How to use it

All commands go through the venv wrapper:

```bash
./run.sh python src/main.py [flags]
```

#### Primary modes (one per run)

| Flag | Argument | Description |
|---|---|---|
| `-u` | — | Update recent OHLCV (last ~100 datapoints) |
| `-b` | — | Backfill full historical OHLCV |
| `-p` | `[DATE]` | Predict candidates for `DATE` (default: latest market date) |
| `-r` | `[DATE]` | Regenerate HTML report from saved scores |
| `-t` | `DATE` | Run backtest starting on `DATE` |
| `-w` | `DATE` | Leave-one-out weight analysis |
| `-f` | `DATE` | Forward-selection weight analysis |
| `-g` | `DATE` | Indicator impact analysis |
| `-o` | — | Optimize indicator weights (grid search) |
| `-q` / `--ibkr-quote` | `SYMBOL [SYMBOL ...]` | Real-time IBKR quotes |
| `-m` / `--monitor` | — | IBKR watchlist polling loop |
| `-i` / `--intraday` | `SYMBOL ENTRY STOP TARGET` | Intraday trade status check |
| `-d` | — | Debug routines |

#### Common secondary flags

| Flag | Used with | Description |
|---|---|---|
| `--symbols SPY,QQQ,...` | `-u`, `-b`, `-p`, `-r`, `-t`, `-w`, `-f`, `-g` | Restrict to specific symbols |
| `--all` | `-u` | Include inactive symbols |
| `--refresh-overviews` | `-u` | Backfill missing overviews |
| `--ov-limit N` | `-u` w/ `--refresh-overviews` | Cap overview refresh count |
| `--resume` | `-b` | Resume interrupted backfill |
| `--limit N` | `-b` | Cap symbols processed |
| `--deep` | `-b` | Deep historical backfill |
| `--indicators X,Y` | `-p`, `-t` | Restrict to listed indicators |
| `--aggregation METHOD` | `-p`, `-t` | Aggregation method (default: `sum`) |
| `--target 1.01` | `-t` | Take-profit factor |
| `--stop 0.98` | `-t` | Stop-loss factor |
| `--hold N` | `-t`, `-w`, `-f`, `-g` | Hold days (defaults: 3/10/10/10) |
| `--workers N` | `-t`, `--motifs` | Parallel worker count |
| `--rescore` | `-t` | Recalculate scores instead of loading saved |
| `--split MODE` | `-t`, `-w` | Split-exit (`fixed_pct` or `atr_tiered`) |
| `--t1-pct`, `--t1-atr`, `--t2-atr` | `-t` | Split-exit tuning |
| `--end DATE` | `-t`, `-w`, `-f`, `-g` | End of date range |
| `--interval N` | `-t`, `-w`, `-f`, `-g` | Step (defaults: 7/7/7/14 days) |
| `--trailing` / `--trailing-mult 2.0` | `-t` | Trailing stop |
| `--strategy baseline\|mean_reversion` | `-t` | Strategy under test |
| `--top N` | `-w`, `-f` | Top-N candidates considered |
| `--min-improvement 0.1` | `-f` | Forward-selection threshold |

#### Journal / hypothesis modes

| Flag | Description |
|---|---|
| `--journal-review [DATE]` | Daily trade review |
| `--journal-weekly DATE` | Weekly summary |
| `--journal-reconcile [DATE]` | Reconcile with IBKR fills |
| `--journal-import-ibkr` | Import executions from IBKR |
| `--journal-import-csv PATH [--legacy]` | Import fills from a CSV |
| `--journal-log-ideas [DATE]` | Retroactively log trade ideas |
| `--evaluate [DATE]` | Evaluate matured signal hypotheses |
| `--motifs [--full] [--symbols ...] [--resume]` | Build motif catalog |

#### Worked examples

```bash
# Daily refresh
./run.sh python src/main.py -u

# Predict for today (latest market date)
./run.sh python src/main.py -p

# Predict for a specific date
./run.sh python src/main.py -p 2026-05-13

# Backfill SPY and QQQ from scratch (need 200+ days for regime EMAs)
./run.sh python src/main.py -b --symbols SPY,QQQ

# Backtest Mean Reversion over a date range
./run.sh python src/main.py -t 2025-01-01 --end 2025-12-31 --interval 7 --strategy mean_reversion

# Real-time quote
./run.sh python src/main.py -q AAPL MSFT
```

### Outputs

- `var/reports/full_report_YYYY-MM-DD.html` — top candidates report (also `email_report_`, `arcade_report_`)
- `var/logs/blueHorseshoe.log` — main pipeline log
- `var/reports/report.txt` — console summary
- `var/journals/backtest_log.csv` — backtest history
- MongoDB `scores` collection — per-date saved scores

---

## 2. FX research (`bh_ftmo`)

### What it does

Downloads OANDA H4/H1 candles into `data/fx_4h.duckdb` and provides the forex
indicators, scoring, strategies and backtest engine built on that data.

### How to use it

```bash
# Fetch the latest bars (cron runs this every 4h)
./run.sh python -m bh_ftmo.data.incremental_update

# Backfill history (resumable)
./run.sh python -m bh_ftmo.data.backfill --years 10 [--symbols --granularities --dry-run]

# Emit signals manually
./run.sh python -m bh_ftmo.predict --equity 10000 [--no-email --symbols --strategies]
```

### Config files

- `src/bh_ftmo_config.json` — challenge params, 40-pair universe, pip sizing, tiers, clusters
- `src/bh_ftmo_weights.json` — scoring weights

---

## Quick reference: which tool when?

| You want to… | Use |
|---|---|
| Refresh equity OHLCV | `main.py -u` |
| Get today's equity picks | `main.py -p` |
| Backtest an equity strategy | `main.py -t DATE` |
| Refresh FX bars | `python -m bh_ftmo.data.incremental_update` |
| Backfill FX history | `python -m bh_ftmo.data.backfill` |
| Pause paper-trader broker mutations | `touch .bh_swing_pause_management` |
