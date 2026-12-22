#!/usr/bin/env bash
# nav.sh [map]   generate the nav mesh and copy it to mapsrc/. Uses the test server, or starts one for the job.
# Gates are opened first, so the mesh covers the ring; the plugin blocks the gate areas in small matches.
set -eu; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"; N="${1:-$MAP}"; F="$SRCDS/cstrike/maps/$N.nav"; R="$REPO/tools/rcon.py"; OWN=; OLD=
finish(){ [ -s "$F" ] || { [ -n "$OLD" ] && cp "$OLD" "$F" && echo "previous nav restored"; }; [ -z "$OWN" ] || "$REPO/tools/server.sh" stop >/dev/null; }; trap finish EXIT
[ -s "$F" ] && { OLD="$BUILD/$N.nav.old"; cp "$F" "$OLD"; }
"$REPO/tools/server.sh" status | grep -q "not running" && { "$REPO/tools/server.sh" start "$N" >/dev/null; OWN=1; }
"$R" "bot_kick; bot_quota 0; sv_cheats 1; changelevel $N" >/dev/null || true; sleep 4
rm -f "$F"
"$R" "sv_cheats 1; ent_fire ph_gate Disable; ent_fire ph_shutter Break; nav_max_view_distance 1500; nav_generate" >/dev/null || true
t=$SECONDS; until [ -s "$F" ]; do sleep 1; [ $((SECONDS - t)) -lt 60 ] || { echo "no nav after 60 s"; exit 1; }; done
sleep 4; "$R" "changelevel $N" >/dev/null || true; sleep 4       # the engine moves on to the next map in the cycle after a build
"$R" status | grep -q "^map *: $N " || { echo "server is not on $N"; exit 1; }
echo "nav: $((SECONDS - t)) s, $(stat -c %s "$F") bytes"; cp "$F" "$REPO/mapsrc/$N.nav"
