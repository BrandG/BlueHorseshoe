# paths.sh -- where BlueHorseshoe keeps the files it writes at runtime.
# Sourced (not executed) by the run_*.sh wrappers and the cron scripts.
# The Python side reads the same locations from src/bh_common/paths.py;
# keep the two files in step.

BH_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BH_VAR_DIR="$BH_REPO/var"
BH_LOG_DIR="$BH_VAR_DIR/logs"
BH_REPORT_DIR="$BH_VAR_DIR/reports"
BH_JOURNAL_DIR="$BH_VAR_DIR/journals"
BH_STATE_DIR="$BH_VAR_DIR/state"
BH_GRAPH_DIR="$BH_VAR_DIR/graphs"
BH_MODEL_DIR="$BH_VAR_DIR/models"
