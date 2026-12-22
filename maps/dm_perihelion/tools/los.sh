#!/usr/bin/env bash
# los.sh: collision-only rebuild, reload, sight report. About 10 seconds.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"; "$REPO/tools/build_map.sh" los | grep -iE 'leak|error|FAILED'; "$REPO/tools/rcon.py" "ph_bots 0; changelevel $MAP" >/dev/null 2>&1
sleep 1.5; python3 -c "import sys; sys.path.insert(0,'$REPO/tools'); import rcon; rcon.wait(limit=30)"; python3 "$REPO/tools/sight.py"
