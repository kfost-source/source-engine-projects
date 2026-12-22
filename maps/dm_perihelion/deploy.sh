#!/usr/bin/env bash
# deploy.sh [SERVER_CSTRIKE_DIR]   copy dist/ into a dedicated server's cstrike folder (default: the test server).
# deploy.sh --client               copy the finished map and its nav mesh, and nothing else, into the installed game's maps folder.
set -euo pipefail; cd "$(dirname "$0")"; . tools/env.sh; [ -s "dist/cstrike/maps/$MAP.bsp" ] || { echo "nothing built yet: run ./build.sh"; exit 1; }
if [ "${1:-}" = --client ]; then
  T="$CSS_CLIENT/cstrike/maps"; [ -d "$T" ] || { echo "no Counter-Strike: Source install at $CSS_CLIENT"; exit 1; }
  for p in $(pgrep -x cstrike_linux64 || true); do case "$(readlink "/proc/$p/cwd" || true)/" in "$CSS_CLIENT"/*) echo "Counter-Strike: Source is running; close it first"; exit 1 ;; esac; done
  for e in bsp nav; do cp "dist/cstrike/maps/$MAP.$e" "$T/.$MAP.$e.new"; mv "$T/.$MAP.$e.new" "$T/$MAP.$e"; cmp "dist/cstrike/maps/$MAP.$e" "$T/$MAP.$e"; done
  echo "copied $MAP.bsp and $MAP.nav into the game's maps folder"; exit 0
fi
T="${1:-$SRCDS/cstrike}"; [ -d "$T/addons/sourcemod/plugins" ] || { echo "$T is not a cstrike folder with SourceMod"; exit 1; }
for f in $(cd dist/cstrike && find . -type f); do mkdir -p "$T/$(dirname "$f")"; cp "dist/cstrike/$f" "$T/$f.new"; mv "$T/$f.new" "$T/$f"; done      # rename, so a running server keeps the files it has open
for p in phtest phjoin; do [ -f "$T/addons/sourcemod/plugins/$p.smx" ] && mkdir -p "$T/addons/sourcemod/plugins/disabled" && mv "$T/addons/sourcemod/plugins/$p.smx" "$T/addons/sourcemod/plugins/disabled/"; done || true
echo "deployed to $T"
