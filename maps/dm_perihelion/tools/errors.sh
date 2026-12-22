#!/usr/bin/env bash
# Plugin errors since the last reload, grouped.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
M="$BUILD/.errors_mark"; [ "$1" = mark ] && { date +%H%M%S >"$M"; exit; }     # errors.sh mark: only report what comes later today
awk -v m="$(cat "$M" 2>/dev/null || echo 0)" '{ t = $4; gsub(/:/, "", t); if (t + 0 >= m + 0) print }' "$SRCDS"/cstrike/addons/sourcemod/logs/errors_"$(date +%Y%m%d)".log 2>/dev/null | sed 's/^L [0-9/]* - [0-9:]*: //' | grep -vE 'Error log file|file session|Info \(map' | cut -c1-150 | sort | uniq -c | sort -rn | head -"${1:-12}"; echo "-- end of errors"
