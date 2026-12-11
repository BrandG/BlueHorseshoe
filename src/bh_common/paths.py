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

# Process logs, plus (for now) the daily HTML reports, trade journals and
# small status files that have always been written alongside them.
LOG_DIR = REPO_ROOT / "src" / "logs"

# Generated HTML and chart images.
GRAPH_DIR = REPO_ROOT / "src" / "graphs"

# Trained model files (*.joblib).
MODEL_DIR = REPO_ROOT / "src" / "models"

# Equities loader state: invalid_symbols.txt and per-symbol fallback files.
STATE_DIR = REPO_ROOT / "src" / "historical_data"

# Symbols that raised during scoring; appended to by the prediction run.
ERROR_SYMBOLS_FILE = REPO_ROOT / "src" / "error_symbols.txt"

# The FTMO book: positions.json, positions_closed.json, orders.json.
BUD_STATE_DIR = REPO_ROOT / "src" / "bud"
