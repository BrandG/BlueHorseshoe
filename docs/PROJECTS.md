# BlueHorseshoe — Project Map

**This is the canonical "what is in this repo" doc.** For *how to run* things
(every flag, every cron line), see [`SUBSYSTEMS_GUIDE.md`](SUBSYSTEMS_GUIDE.md).

BlueHorseshoe is a US-equity prediction engine plus an FX research package.

```
BlueHorseshoe
│
├── Equities engine   src/bluehorseshoe/ + src/main.py     data, scoring, prediction, reports (IBKR)
├── FX research       src/bh_ftmo/                         OANDA data, indicators, scoring, backtests
├── Brokers           src/bh_brokers/                      IBKRClient
└── Shared            src/bh_common/                       paths, email, kill switch
```

Import rules between these are enforced by `./run.sh ./lint.sh --imports`
(see `.importlinter`): the equities and FX sides share only `bh_common`.

> **Removed 2026-12-11.** The repo used to be organised as two named products,
> GORDON (equities) and BUD (forex/FTMO). The live-trading layers of both were
> deleted: `src/gordon/` and `src/bh_swing/` (post-fill swing management of
> IBKR positions) and `src/bud/` (the FTMO auto traders, briefing, lot sizing
> and position book), with their wrappers, tests and cron comments. Recover the
> code from git tag `pre-cleanup-2026-12-11`; their runtime files (journals,
> logs, state) are archived in `/root/bh-backups/gordon-bud-swing-removed-2026-12-11/`.
> Documents under `docs/planning/` still use the old names as history.

---

## Equities engine (IBKR)

- **Code:** `src/bluehorseshoe/` + `src/main.py` CLI
- **Does:** ingests OHLCV → DuckDB, scores ~11k NASDAQ stocks on its strategies,
  adds ML win-prob / stop-loss overlays, writes an HTML report, and — if
  `PAPER_TRADING_ENABLED=true` — submits bracket orders to the IBKR **paper**
  account (`PaperTrader`, client_id=1).
- **Runs:** `run_daily_data_only.sh` @ 01:00 Tue–Sat (data + scores only since
  the 2026-08-07 trading stand-down).
- **Note:** nothing in the repo manages positions after they fill any more.
  The `range_support` strategy has no take-profit: it exits on a broker
  trailing stop, and the time cap the removed swing manager enforced is gone.

## FX research (`bh_ftmo`)

- **Code:** `src/bh_ftmo/` — OANDA data ingestion (`data/`), forex indicators
  (`indicators/`), scoring and strategies (`analysis/`), backtests (`backtest/`),
  and the `bh_ftmo.predict` signal CLI.
- **Runs:** `bh_ftmo.data.incremental_update` every 4h (cron). Everything else
  is manual.

## Cross-cutting infrastructure

- **IB Gateway watchdog / restart** (`run_ibgw_*.sh`) — keeps the IBKR Gateway
  container healthy.
- **MongoDB** — scores, journal, overviews.
- **DuckDB** — `data/ohlcv.duckdb` (equities), `data/fx_4h.duckdb` (FX).
- **Backup** (`backup.sh`), **venv wrapper** (`run.sh`).
