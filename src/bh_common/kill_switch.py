"""The operator kill switch: a sentinel file that pauses broker mutations.

Touch the file from any SSH session and every process that checks it stops
placing or modifying orders on its next pass; remove it to resume. It lives
here, below every package, so any process that touches the broker can honour
the same switch. Today that is the equities engine, before it executes staged
orders. The file name predates the removal of the ``bh_swing`` package and is
kept so existing runbooks still work.
"""
import os

from bh_common.paths import KILL_SWITCH_FILE

KILL_SWITCH_PATH = str(KILL_SWITCH_FILE)


def kill_switch_inactive(path: str = KILL_SWITCH_PATH) -> tuple[bool, str]:
    """Pause all mutations if the sentinel file exists.

    Touch ``/root/BlueHorseshoe/.bh_swing_pause_management`` from any SSH
    session to halt management within one tick. ``rm`` resumes.
    """
    if os.path.exists(path):
        return False, f"kill switch active: {path} exists"
    return True, "kill switch clear"
