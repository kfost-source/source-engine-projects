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
  los)   ;;                                                  # collision only, for line-of-sight tests
  final) step vvis vvis -low -game "$G" "$F"; step vrad vrad -low -both -final -StaticPropLighting -StaticPropPolys -TextureShadows -game "$G" "$F" ;;
  *)     step vvis vvis -low -fast -game "$G" "$F"; step vrad vrad -low -ldr -fast -game "$G" "$F" ;;
esac
if [ "$MODE" != grey ] && [ "$MODE" != los ]; then
  python3 tools/pack.py "$D/$MAP.vmf" "$D/pack.txt"
  ( cd "$SDK/bin/x64"; runtool bspzip -game "$G" -addlist "$F.bsp" "$(winpath "$D/pack.txt")" "$F.packed.bsp" ) >"$D/pack.log" 2>&1 || { echo "pack FAILED"; tail -5 "$D/pack.log"; exit 1; }
  [ -s "$D/$MAP.packed.bsp" ] || { echo "pack wrote nothing"; tail -5 "$D/pack.log"; exit 1; }
  mv "$D/$MAP.packed.bsp" "$D/$MAP.bsp"; python3 tools/checkbsp.py "$D/$MAP.bsp"
fi
# replace by rename, so a running server or client keeps the file it has open
for d in "$SRCDS" "$WORK/client"; do [ -d "$d/cstrike" ] || continue; mkdir -p "$d/cstrike/maps"; cp "$D/$MAP.bsp" "$d/cstrike/maps/.$MAP.new"; mv "$d/cstrike/maps/.$MAP.new" "$d/cstrike/maps/$MAP.bsp"; done
ls -la "$D/$MAP.bsp" | awk '{printf "bsp %.1f MB\n", $5/1048576}'
