#!/usr/bin/env bash
# dist.sh   collect the built files into dist/cstrike, laid out like a game folder.
set -euo pipefail; . "$(dirname "${BASH_SOURCE[0]}")/env.sh"; D="$REPO/dist/cstrike"
mkdir -p "$D"/{maps,cfg,custom/perihelion} "$D"/addons/sourcemod/{plugins,gamedata,configs/perihelion}
cp "$BUILD/map/$MAP.bsp" "$REPO/mapsrc/$MAP.nav" "$D/maps/"
cp "$BUILD/plugins/perihelion.smx" "$D/addons/sourcemod/plugins/"; cp "$REPO/scripting/gamedata/perihelion.games.txt" "$D/addons/sourcemod/gamedata/"
cp "$REPO/configs/maps/"*.cfg "$D/addons/sourcemod/configs/perihelion/"; cp "$REPO/configs/perihelion.cfg" "$REPO/configs/modes/"*.cfg "$D/cfg/"
cp "$REPO/configs/perihelion_bots.db" "$D/custom/perihelion/botprofile.db"
( cd "$D" && find . -type f | sort | xargs ls -la | awk '{printf "%9d  %s\n", $5, $9}' )
