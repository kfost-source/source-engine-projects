#!/usr/bin/env bash
# Build dm_dyeworks into build/.   ./compile.sh fast | final     (THREADS=n limits CPU use, default 4)
set -u
MODE="${1:-fast}"; cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
. tools/env.sh; setup_sdk; mkdir -p build; T="${THREADS:-4}"
[ -d materials/dyeworks ] || python3 textures.py || exit 1
python3 dm_dyeworks.py $([ "$MODE" = final ] && echo --radar) || exit 1
GD="$(winpath "$SDK/cstrike")"; BASE="$(winpath "build/$NAME")"
rm -f "build/$NAME.bsp" "build/$NAME.log" "build/$NAME.lin"
runtool vbsp -game "$GD" "$BASE" >/dev/null 2>&1
[ -f "build/$NAME.bsp" ] && [ ! -f "build/$NAME.lin" ] || { echo "vbsp failed or map leaks"; tail -30 "build/$NAME.log"; exit 1; }
if [ "$MODE" = final ]; then V=""; L="-both -final -StaticPropLighting -StaticPropPolys -TextureShadows"; else V="-fast"; L="-both -fast -StaticPropLighting"; fi
runtool vvis -threads "$T" $V -game "$GD" "$BASE" >/dev/null 2>&1
runtool vrad -threads "$T" $L -game "$GD" "$BASE" >/dev/null 2>&1
# embed our materials, radar and description so the .bsp stands alone
: > build/packlist.txt
for d in materials content; do [ -d $d ] && ( cd $d && find . -type f | sed 's#^\./##' ) | while read -r f; do
  p="$f"; [ $d = materials ] && p="materials/$f"; printf '%s\n%s\n' "$p" "$(winpath "$d/$f")" >> build/packlist.txt; done; done
rm -f "build/packed.bsp"
( cd "$SDK/bin/x64" && nice -n 19 "$PROTON/proton" run ./bspzip.exe -game "$GD" -addlist "$BASE.bsp" "$(winpath "$MAPDIR/build/packlist.txt")" "$(winpath "$MAPDIR/build/packed.bsp")" ) > build/bspzip.log 2>&1
[ -s build/packed.bsp ] || { echo "bspzip failed"; tail -5 build/bspzip.log; exit 1; }
mv build/packed.bsp "build/$NAME.bsp"; echo "built build/$NAME.bsp ($(stat -c %s "build/$NAME.bsp") bytes)"
