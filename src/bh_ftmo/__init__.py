"""Forex/FTMO research + backtest engine (H4 trading system).

Product map: docs/PROJECTS.md. The live channels that used to ride on this
package (the ``bud`` auto traders, briefing and position tools) were removed
on 2026-12-11; what remains is data ingestion, indicators, scoring and backtests.

Isolated from the equities pipeline: OANDA data ingestion (``data/``),
forex-native indicators (``indicators/``), multi-pair scoring and strategies
(``analysis/``), and execution (``trading/``). See
docs/planning/BH_FTMO_PLAN.md for the multi-phase plan.

The Phase-0 seed (``bh_ftmo/main.py``, a copy of the now-retired ``bh_lite.py``)
was removed once the isolated H4 engine and the bh_briefing tools superseded it.
"""
