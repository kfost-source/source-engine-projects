#!/usr/bin/env bash
# launch.sh tdm|dom|hp|50bots [--client]   start the server in that mode; --client also opens the windowed test client and joins.
# launch.sh stop                           stop both.
set -euo pipefail; cd "$(dirname "$0")"; . tools/env.sh; M="${1:-}"
case "$M" in
  stop) tools/client.sh stop; tools/server.sh stop; exit 0 ;;
  tdm|dom|hp|50bots) ;;
  *) echo "usage: ./launch.sh tdm|dom|hp|50bots [--client]   or   ./launch.sh stop"; exit 2 ;;
esac
if tools/server.sh status | grep -q "not running"; then CORES="${CORES:-0-2}" tools/server.sh start "$MAP"; else tools/rcon.py "changelevel $MAP" >/dev/null 2>&1 || true; sleep 2; fi
for i in $(seq 40); do tools/rcon.py ph_kc 2>/dev/null | grep -q "settings 1" && break; [ "$i" = 40 ] && { echo "the plugin did not load; see tools/server.sh log"; exit 1; }; sleep 0.5; done
tools/rcon.py "exec perihelion_$M.cfg" >/dev/null; sleep 1; tools/rcon.py ph_start >/dev/null
echo "running: $M on $MAP. Join from the game's console:  connect $(lan_ip):${PORT:-27015}"
[ "${2:-}" = --client ] && tools/client.sh start "+connect $(lan_ip):${PORT:-27015}" || true
