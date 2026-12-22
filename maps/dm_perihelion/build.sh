#!/usr/bin/env bash
# build.sh [--fast]   Build everything from source into dist/: textures, sky, radar, map, nav mesh, plugin and settings.
#   The default is the final compile (full visibility, HDR and LDR light); --fast is for quick looks.
set -euo pipefail; cd "$(dirname "$0")"; . tools/env.sh; MODE=final; [ "${1:-}" = --fast ] && MODE=fast
python3 mapsrc/make_textures.py; python3 mapsrc/make_sky.py; python3 mapsrc/make_overview.py; python3 tools/make_botprofiles.py; python3 tools/make_cfg.py
tools/build_map.sh "$MODE"
[ "$MODE" = fast ] || tools/cubemaps.sh
if [ -n "${NAV:-}" ] || [ ! -s "mapsrc/$MAP.nav" ] || [ mapsrc/generate.py -nt "mapsrc/$MAP.nav" ]; then tools/nav.sh; else echo "nav mesh is up to date (NAV=1 forces a new one)"; fi
tools/build_plugins.sh
tools/dist.sh
