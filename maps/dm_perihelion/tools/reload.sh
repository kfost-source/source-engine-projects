#!/usr/bin/env bash
# Rebuild plugins and hot-reload them on the running server.  reload.sh [plugin names...]
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"; set -e
L="$SRCDS/cstrike/addons/sourcemod/logs"; rm -f "$L"/errors_*.log
"$REPO/tools/build_plugins.sh" "$REPO/scripting/perihelion.sp" $(for d in "$@"; do echo "$REPO/scripting/dev/$d.sp"; done)
for p in perihelion "$@"; do
  r="$("$REPO/tools/rcon.py" "sm plugins reload $p")"
  case "$r" in *"not loaded"*) r="$("$REPO/tools/rcon.py" "sm plugins load $p")";; esac
  echo "$r"
done
