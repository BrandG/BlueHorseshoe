#!/usr/bin/env bash
#
# run_crontab_drift_check.sh — warn when the live crontab diverges from the
# version-controlled snapshot at ops/crontab.txt.
#
# ops/crontab.txt is a manually-maintained source-of-truth copy of the crontab.
# Nothing forces the two to stay in sync, so an edit to `crontab -l` that isn't
# re-dumped here drifts silently. This check catches that: silent when in sync,
# logs a timestamped unified diff when they diverge.
#
# NOTE: the snapshot is box-wide, not BlueHorseshoe-only. It covers the whole
# root crontab, dailyLitBits entries included. Reconcile it after ANY cron
# change, whichever project the change belongs to.
#
# 2026-11-05: added an email alert. Before this the only output was the log
# below, which nothing reads — drift from 2026-10-28 to 2026-11-05 (a
# dailyLitBits acquire.py entry) logged a diff every morning for 9 days
# unnoticed. The check was working; it just had no bell.
#
# Silent on a healthy box; logs only on drift. Modeled on run_ibgw_watchdog.sh.

set -uo pipefail

REPO="/root/BlueHorseshoe"
source "$REPO/paths.sh"
SNAPSHOT="$REPO/ops/crontab.txt"
LOG="$BH_LOG_DIR/crontab_drift.log"
ALERT_STATE="$BH_STATE_DIR/.crontab_drift.last_alert"

ts() { date -u '+%Y-%m-%dT%H:%M:%SZ'; }

# ── Email alert ────────────────────────────────────────────────────────
# Reuses the SMTP credentials backup.conf already exports from .env, so mail
# for this box stays configured in one place.
#
# Subject and body go through the ENVIRONMENT, not interpolated into the
# Python source the way backup.sh does it. A crontab diff can contain quotes,
# `$` and backticks; an interpolating heredoc would either break on them or
# let the shell expand them. Failure here is always non-fatal.
send_alert() {
    local subject="$1" body="$2"
    if [[ ! -f "$REPO/backup.conf" ]]; then
        echo "$(ts)   (no backup.conf - cannot load SMTP creds, no email sent)" >> "$LOG"
        return 0
    fi
    # shellcheck source=/dev/null
    source "$REPO/backup.conf" >/dev/null 2>&1 || return 0
    if [[ -z "${SMTP_SERVER:-}" || -z "${EMAIL_RECIPIENT:-}" ]]; then
        echo "$(ts)   (SMTP not configured - no email sent)" >> "$LOG"
        return 0
    fi
    _ALERT_SUBJECT="$subject" _ALERT_BODY="$body" \
    _ALERT_HOST="$(hostname)" _ALERT_TIME="$(ts)" \
    python3 -I - 2>&1 <<'PYEOF' | sed 's/^/  /' >> "$LOG"
import os, smtplib
from email.mime.text import MIMEText

msg = MIMEText(
    f"{os.environ.get('_ALERT_BODY', '')}\n\n"
    f"Host: {os.environ.get('_ALERT_HOST', '')}\n"
    f"Time: {os.environ.get('_ALERT_TIME', '')}\n"
)
msg["Subject"] = f"[BlueHorseshoe] {os.environ.get('_ALERT_SUBJECT', 'Alert')}"
msg["From"] = os.environ.get("EMAIL_SENDER", "cron@localhost")
msg["To"] = os.environ.get("EMAIL_RECIPIENT", "")
try:
    with smtplib.SMTP(os.environ["SMTP_SERVER"],
                      int(os.environ.get("SMTP_PORT", 587))) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.sendmail(msg["From"], [msg["To"]], msg.as_string())
    print("alert email sent")
except Exception as e:
    print(f"WARNING: alert email failed (non-fatal): {e}")
PYEOF
}

# Alert only when the drift is new or has CHANGED. Without this the check
# would mail an identical diff every morning until someone reconciles it —
# the 9-day October episode would have sent 9 identical emails. State is
# cleared once back in sync, so a fresh drift later alerts again.
alert_once() {
    local subject="$1" body="$2" cur prev
    cur=$(printf '%s' "$body" | sha256sum | cut -d' ' -f1)
    prev=$(cat "$ALERT_STATE" 2>/dev/null || true)
    if [[ "$cur" != "$prev" ]]; then
        send_alert "$subject" "$body"
        printf '%s\n' "$cur" > "$ALERT_STATE" 2>/dev/null || true
    else
        echo "$(ts)   (unchanged since last alert - no repeat email)" >> "$LOG"
    fi
}

FIX_HINT="fix: crontab -l > $SNAPSHOT   (then commit)  OR   crontab $SNAPSHOT   (to restore)"

if [[ ! -f "$SNAPSHOT" ]]; then
    echo "$(ts) DRIFT: snapshot missing at $SNAPSHOT" >> "$LOG"
    alert_once "crontab snapshot MISSING" \
"The crontab snapshot is missing entirely:
  $SNAPSHOT

Nothing is comparing the live crontab against version control until this is
restored. Recover it from git, or re-dump it with:
  crontab -l > $SNAPSHOT"
    exit 1
fi

# diff exits 0 when identical, 1 when different. Compare live crontab to snapshot.
#
# --label is load-bearing, not cosmetic: without it `diff -u` writes each file's
# mtime into the ---/+++ header, and the live side is a /dev/fd/NN process
# substitution whose timestamp changes every run. That made the alert-dedup hash
# different every time, so the "don't repeat the same alert" logic never fired.
if ! d=$(diff -u --label "snapshot ($SNAPSHOT)" --label "live (crontab -l)" \
             "$SNAPSHOT" <(crontab -l 2>/dev/null) 2>&1); then
    {
        echo "$(ts) DRIFT: live crontab differs from $SNAPSHOT"
        echo "  (--- = snapshot in git, +++ = live crontab)"
        echo "$d" | sed 's/^/  /'
        echo "  $FIX_HINT"
        echo
    } >> "$LOG"
    alert_once "crontab drift detected" \
"The live crontab no longer matches its snapshot in git.

  snapshot: $SNAPSHOT  (--- lines below)
  live:     crontab -l                      (+++ lines below)

$d

$FIX_HINT

Reminder: the snapshot is box-wide. It covers every project's cron entries,
dailyLitBits included, so reconcile it after any cron change."
    exit 1
fi

# In sync. Clear the alert state so a future drift is treated as new.
rm -f "$ALERT_STATE" 2>/dev/null || true
exit 0
