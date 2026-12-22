#!/usr/bin/env bash
# Compile plugins with the server's own spcomp and install them.  build_plugins.sh [file.sp ...]
set -eu
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
SM="$SRCDS/cstrike/addons/sourcemod"; mkdir -p "$BUILD/plugins"
[ $# -gt 0 ] || set -- "$REPO/scripting/perihelion.sp"
cp "$REPO"/scripting/gamedata/*.txt "$SM/gamedata/"
mkdir -p "$SM/configs/perihelion"; cp "$REPO"/configs/maps/*.cfg "$SM/configs/perihelion/" 2>/dev/null || true
mkdir -p "$SRCDS/cstrike/custom/perihelion"; cp "$REPO/configs/perihelion_bots.db" "$SRCDS/cstrike/custom/perihelion/botprofile.db"      # read when the server starts
for f in "$@"; do rm -f "$BUILD/plugins/$(basename "$f" .sp).smx"; n="$(basename "$f" .sp)"
  # the compiler stores full source paths in the plugin, so it works on a copy in a neutral folder
  T="$(mktemp -d /tmp/ph_build.XXXXXX)"; cp -r "$(dirname "$(readlink -f "$f")")" "$T/scripting"; cp -r "$SM/scripting/include" "$T/include"
  "$SM/scripting/spcomp64" "$T/scripting/$(basename "$f")" -i"$T/include" -i"$T/scripting/include" -o"$BUILD/plugins/$n.smx" -O2 -v0 | sed "s#$T/##" | grep -vE '^$|^-*\^$' || true
  rm -rf "$T"
  [ -f "$BUILD/plugins/$n.smx" ] || { echo "BUILD FAILED: $n"; exit 1; }
  cp "$BUILD/plugins/$n.smx" "$SM/plugins/"; echo "installed $n.smx"
done
