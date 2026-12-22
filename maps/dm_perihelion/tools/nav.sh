#!/usr/bin/env bash
# nav.sh [map]   generate the nav mesh and copy it to mapsrc/. Uses the test server, or starts one for the job.
# Gates are opened first, so the mesh covers the ring; the plugin blocks the gate areas in small matches.
set -eu; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"; N="${1:-$MAP}"; F="$SRCDS/cstrike/maps/$N.nav"; R="$REPO/tools/rcon.py"; OWN=; OLD=
finish(){ [ -s "$F" ] || { [ -n "$OLD" ] && cp "$OLD" "$F" && echo "previous nav restored"; }; [ -z "$OWN" ] || "$REPO/tools/server.sh" stop >/dev/null; }; trap finish EXIT
[ -s "$F" ] && { OLD="$BUILD/$N.nav.old"; cp "$F" "$OLD"; }
"$REPO/tools/server.sh" status | grep -q "not running" && { "$REPO/tools/server.sh" start "$N" >/dev/null; OWN=1; }
"$R" "bot_kick; bot_quota 0; sv_cheats 1; changelevel $N" >/dev/null || true; sleep 4
rm -f "$F"
# The generator walks straight through brushes that can be switched off. The fallen car is one (it leaves in the finale), so mark it always solid here.
mkdir -p "$SRCDS/cstrike/scripts/vscripts"; cat >"$SRCDS/cstrike/scripts/vscripts/ph_navsolid.nut" <<'NUT'
local e = Entities.FindByName(null, "ph_car_fallen"); if (e) { NetProps.SetPropInt(e, "m_iSolidity", 2); printl("car solid for the nav: " + NetProps.GetPropInt(e, "m_iSolidity")); }
NUT
"$R" "sv_cheats 1; script_execute ph_navsolid" | grep "car solid" || [ "$N" != "$MAP" ] || { echo "could not mark the car solid"; exit 1; }
"$R" "sv_cheats 1; ent_fire ph_gate Disable; ent_fire ph_shutter Break; nav_max_view_distance 1500; nav_generate" >/dev/null || true
t=$SECONDS; until [ -s "$F" ]; do sleep 1; [ $((SECONDS - t)) -lt 60 ] || { echo "no nav after 60 s"; exit 1; }; done
sleep 4; "$R" "changelevel $N" >/dev/null || true; sleep 4       # the engine moves on to the next map in the cycle after a build
"$R" status | grep -q "^map *: $N " || { echo "server is not on $N"; exit 1; }
cp "$F" "$BUILD/$N.nav.raw"; [ "$N" != "$MAP" ] || [ ! -f "$SRCDS/cstrike/addons/sourcemod/plugins/phtest.smx" ] || { python3 "$REPO/tools/navlinks.py" "$F" --fix | grep -v -- "->"; "$R" "changelevel $N" >/dev/null || true; sleep 4; }     # drops into a floor or a rail: out
echo "nav: $((SECONDS - t)) s, $(stat -c %s "$F") bytes"; cp "$F" "$REPO/mapsrc/$N.nav"
