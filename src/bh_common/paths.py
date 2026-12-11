"""Where BlueHorseshoe keeps the files it writes at runtime.

This is the single place that knows these locations. Everything else imports
the constants below instead of building a path from ``__file__`` or from the
current directory. The shell wrappers get the same values from ``paths.sh``
at the repo root; keep the two files in step.

Standard library only, so any package or script can import it cheaply.
"""
from pathlib import Path

# src/bh_common/paths.py -> repo root
REPO_ROOT = Path(__file__).resolve().parents[2]

# Everything the system writes while it runs lives under var/, outside src/.
VAR_DIR = REPO_ROOT / "var"

# Process logs only: what a run printed, safe to rotate and delete.
LOG_DIR = VAR_DIR / "logs"

# Output made for a person to read: the daily HTML reports, briefings,
# analysis and sweep CSVs. Regenerable.
REPORT_DIR = VAR_DIR / "reports"

# Append-only records of what was traded, filled or simulated. Not
# regenerable -- back these up.
JOURNAL_DIR = VAR_DIR / "journals"

# Generated HTML and chart images.
GRAPH_DIR = VAR_DIR / "graphs"

# Trained model files (*.joblib).
MODEL_DIR = VAR_DIR / "models"

# Small files a process reads back on its next run: pipeline status, caches,
# skip lists, invalid_symbols.txt and the per-symbol fallback files.
STATE_DIR = VAR_DIR / "state"

# Symbols that raised during scoring; appended to by the prediction run.
ERROR_SYMBOLS_FILE = STATE_DIR / "error_symbols.txt"

# Operator kill switch (see bh_common.kill_switch). Kept at the repo root, where
# operators have always touched it.
KILL_SWITCH_FILE = REPO_ROOT / ".bh_swing_pause_management"

# The FTMO book: positions.json, positions_closed.json, orders.json.
BUD_STATE_DIR = STATE_DIR / "bud"
