#!/usr/bin/env bash
# Compile plugins with the server's own spcomp and install them.  build_plugins.sh [file.sp ...]
set -eu
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
SM="$SRCDS/cstrike/addons/sourcemod"; mkdir -p "$BUILD/plugins"
[ $# -gt 0 ] || set -- "$REPO/scripting/perihelion.sp"
for f in "$@"; do n="$(basename "$f" .sp)"
  "$SM/scripting/spcomp64" "$f" -i"$SM/scripting/include" -i"$REPO/scripting/include" -o"$BUILD/plugins/$n.smx" -O2 -v0 | grep -vE '^$' || true
  [ -f "$BUILD/plugins/$n.smx" ] && cp "$BUILD/plugins/$n.smx" "$SM/plugins/" && echo "installed $n.smx"
done
