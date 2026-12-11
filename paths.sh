# paths.sh -- where BlueHorseshoe keeps the files it writes at runtime.
# Sourced (not executed) by the run_*.sh wrappers and the cron scripts.
# The Python side reads the same locations from src/bh_common/paths.py;
# keep the two files in step.

BH_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BH_LOG_DIR="$BH_REPO/src/logs"
BH_GRAPH_DIR="$BH_REPO/src/graphs"
BH_MODEL_DIR="$BH_REPO/src/models"
