#!/usr/bin/env bash
# Plugin errors since the last reload, grouped.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cat "$SRCDS"/cstrike/addons/sourcemod/logs/errors_*.log 2>/dev/null | sed 's/^L [0-9/]* - [0-9:]*: //' | grep -vE 'Error log file|file session|Info \(map' | cut -c1-150 | sort | uniq -c | sort -rn | head -"${1:-12}"; echo "-- end of errors"
