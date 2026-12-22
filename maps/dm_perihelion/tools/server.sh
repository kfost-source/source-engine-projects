#!/usr/bin/env bash
# Start / stop the dedicated test server.
#   tools/server.sh start [map] [extra srcds args...]     tools/server.sh stop | status | log
set -u
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
PORT="${PORT:-27015}"; SLOTS="${SLOTS:-64}"; TICKARGS="${TICKARGS:-}"; ARCH="${ARCH:-32}"   # 32-bit SourceMod has a JIT, the 64-bit build is interpreter only
PIDF="$SRCDS/srcds_$PORT.pid"; LOG="$SRCDS/console_$PORT.log"
alive(){ [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
case "${1:-}" in
  start)
    shift; M="${1:-$MAP}"; [ $# -gt 0 ] && shift
    alive && { echo "already running, pid $(cat "$PIDF")"; exit 1; }
    python3 -c "import sys; sys.path.insert(0,'$REPO/tools'); import rcon; rcon.password()"
    cd "$SRCDS" || exit 1
    if [ "$ARCH" = 64 ]; then BIN=./srcds_linux64; LIB="bin/linux64:cstrike/bin/linux64"; else BIN=./srcds_linux; LIB="bin:cstrike/bin"; fi
    # The password goes in through a private cfg, never on the command line.
    ( umask 077; echo "rcon_password \"$(cat "$REPO/tools/.rcon_pw")\"" > cstrike/cfg/rcon_local.cfg )
    LD_LIBRARY_PATH=".:$LIB:${LD_LIBRARY_PATH:-}" setsid nohup taskset -c "${CORES:-0,1}" "$BIN" -game cstrike -console -usercon -insecure -nohltv \
      -ip "${IP:-0.0.0.0}" -port "$PORT" -maxplayers "$SLOTS" $TICKARGS +sv_lan "${LAN:-1}" +exec rcon_local.cfg +map "$M" "$@" \
      > "$LOG" 2>&1 < /dev/null &
    echo $! > "$PIDF"; echo "started pid $! map $M port $PORT slots $SLOTS"
    # return as soon as rcon answers instead of sleeping a fixed time
    PORT="$PORT" python3 -c "import sys; sys.path.insert(0,'$REPO/tools'); import rcon; rcon.wait(limit=${BOOT_LIMIT:-60})" || { tail -20 "$LOG"; exit 1; } ;;
  stop) alive && { kill "$(cat "$PIDF")"; for _ in $(seq 20); do alive || break; sleep 0.5; done; alive && kill -9 "$(cat "$PIDF")"; }; rm -f "$PIDF"; echo stopped ;;
  status) if alive; then ps -o pid,etime,%cpu,rss,nlwp,args -p "$(cat "$PIDF")" | cut -c1-140; else echo "not running"; fi ;;
  log) tail -n "${2:-60}" "$LOG" ;;
  *) echo "usage: $0 start [map] [args] | stop | status | log [n]"; exit 2 ;;
esac
