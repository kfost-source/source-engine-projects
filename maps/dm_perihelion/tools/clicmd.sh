#!/usr/bin/env bash
# Run console commands in the test client.  clicmd.sh "cmd" ...    shot: clicmd.sh --shot name -> build/shots/name.jpg
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"; export PORT="${CPORT:-27025}"
if [ "${1:-}" = --shot ]; then mkdir -p "$BUILD/shots"; S="$WORK/client/cstrike/screenshots"
  for n in "${@:2}"; do rm -f "$S/$n.jpg"; python3 "$REPO/tools/rcon.py" "jpeg $n 90" >/dev/null
    for _ in $(seq 40); do [ -s "$S/$n.jpg" ] && break; sleep 0.05; done; sleep 0.1; mv "$S/$n.jpg" "$BUILD/shots/$n.jpg" && echo "build/shots/$n.jpg"; done
else python3 "$REPO/tools/rcon.py" "$@"; fi
