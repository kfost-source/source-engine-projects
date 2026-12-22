#!/usr/bin/env bash
# cubemaps.sh   bake reflections into the finished map with the test client (LDR, then HDR), then install the result.
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"; B="$WORK/client/cstrike/maps/$MAP.bsp"; C="$REPO/tools/rcon.py"; T="$REPO/tools"
"$T/client.sh" status | grep -q "not running" || "$T/client.sh" stop
cp "$BUILD/map/$MAP.bsp" "$B"; A=$(stat -c %s "$B")
for H in 0 2; do
  "$T/client.sh" start +mat_hdr_level $H +mat_specular 0 +map "$MAP" >/dev/null
  S="$(stat -c '%Y %s' "$B")"
  python3 - "$H" <<PY
import sys, time; sys.path.insert(0, "$T"); import rcon
c = rcon.wait(port=${CPORT:-27025}, limit=30); t = time.time()
while time.time() - t < 60 and '$MAP' not in c.cmd('status'): time.sleep(.5)
time.sleep(3); c.cmd('sv_cheats 1; cl_drawhud 0; r_drawviewmodel 0'); c.cmd('buildcubemaps')
PY
  for i in $(seq 60); do sleep 1; [ "$(stat -c '%Y %s' "$B")" != "$S" ] && { sleep 3; break; }; [ "$i" = 60 ] && { echo "cubemaps did not build (hdr $H)"; "$T/client.sh" stop; exit 1; }; done
  "$T/client.sh" stop >/dev/null
done
cp "$B" "$BUILD/map/$MAP.bsp"; cp "$B" "$SRCDS/cstrike/maps/.$MAP.new"; mv "$SRCDS/cstrike/maps/.$MAP.new" "$SRCDS/cstrike/maps/$MAP.bsp"
echo "cubemaps baked: $((A / 1024)) KB -> $(($(stat -c %s "$B") / 1024)) KB"
