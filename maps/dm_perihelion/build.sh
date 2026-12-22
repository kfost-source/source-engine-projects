#!/usr/bin/env bash
# build.sh [--fast]   Build everything from source into dist/: textures, sky, radar, map, nav mesh, plugin and settings.
#   The default is the final compile (full visibility, HDR and LDR light); --fast is for quick looks.
set -euo pipefail; cd "$(dirname "$0")"; . tools/env.sh; MODE=final; [ "${1:-}" = --fast ] && MODE=fast
python3 mapsrc/make_textures.py; python3 mapsrc/make_sky.py; python3 mapsrc/make_overview.py; python3 tools/make_botprofiles.py; python3 tools/make_cfg.py
tools/build_map.sh "$MODE"
[ "$MODE" = fast ] || { tools/cubemaps.sh; cp "build/map/$MAP.vmf" mapsrc/; }          # the copy in mapsrc/ is for opening in Hammer; generate.py is the source
# the nav mesh stores the size of the map file it was made for, and the reflections change that size
navfits(){ [ "$(od -An -tu4 -j12 -N4 "mapsrc/$MAP.nav" 2>/dev/null | tr -d ' ')" = "$(stat -c %s "build/map/$MAP.bsp")" ]; }
if [ -n "${NAV:-}" ] || ! navfits; then tools/nav.sh; navfits || { echo "the nav mesh does not match the map"; exit 1; }; else echo "nav mesh is up to date (NAV=1 forces a new one)"; fi
tools/build_plugins.sh
tools/dist.sh
