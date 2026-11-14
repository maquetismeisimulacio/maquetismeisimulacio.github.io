#!/usr/bin/env bash
# Sincronitza el calendari públic de Google Calendar amb content/calendari/
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 scripts/sync_calendar.py "$@"
