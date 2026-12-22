#!/usr/bin/env bash
# build_map.sh [grey|fast|final]   generate the VMF, compile it and copy the BSP to the test server.
#   grey: dev textures, fast light   fast: real textures, fast light   final: full vis and light
set -euo pipefail
cd "$(dirname "$0")/.."; . tools/env.sh; setup_sdk
MODE="${1:-fast}"; D="$BUILD/map"; mkdir -p "$D"
python3 mapsrc/generate.py "$D/$MAP.vmf" $([ "$MODE" = grey ] && echo --grey)
G="$(winpath "$SDK/cstrike")"; F="$(winpath "$D/$MAP")"
step(){ local n="$1"; shift; local t=$SECONDS; if ! runtool "$@" >"$D/$n.log" 2>&1; then echo "$n FAILED"; tail -15 "$D/$n.log"; exit 1; fi
  echo "$n $((SECONDS - t)) s"; tr -d '\r' <"$D/$n.log" | grep -iE 'leak|warning|error|missing|not found|too many|degenerate|bad ' | sort | uniq -c | head -12 || true; }
rm -f "$D/$MAP".{bsp,prt,lin,log}
step vbsp vbsp -low -game "$G" "$F"
[ -f "$D/$MAP.lin" ] && { echo "LEAK: see $D/$MAP.lin"; exit 1; }
case "$MODE" in
  final) step vvis vvis -low -game "$G" "$F"; step vrad vrad -low -both -final -StaticPropLighting -StaticPropPolys -TextureShadows -game "$G" "$F" ;;
  *)     step vvis vvis -low -fast -game "$G" "$F"; step vrad vrad -low -ldr -fast -game "$G" "$F" ;;
esac
mkdir -p "$SRCDS/cstrike/maps"; cp "$D/$MAP.bsp" "$SRCDS/cstrike/maps/"
[ -d "$WORK/client/cstrike" ] && { mkdir -p "$WORK/client/cstrike/maps"; cp "$D/$MAP.bsp" "$WORK/client/cstrike/maps/"; }
ls -la "$D/$MAP.bsp" | awk '{printf "bsp %.1f MB\n", $5/1048576}'
