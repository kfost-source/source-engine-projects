#!/usr/bin/env bash
# (bwrap gives it a private /tmp: the engine allows one instance per lock file there, and another project may hold it.)
# Private windowed test client on port 27065. Runs from .work/client, so the real game install and settings stay untouched.
#   tools/client.sh start [+args] | stop | status
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
CL="$MAPDIR/.work/client"; PIDF="$CL/client.pid"
alive(){ [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null && grep -qa cstrike_linux64 "/proc/$(cat "$PIDF")/cmdline"; }
case "${1:-}" in
 start) shift; alive && { echo already running; exit 1; }
  mkdir -p "$CL"/cstrike/{cfg,maps,custom} "$CL/platform"; ln -sfn "$CSS/bin" "$CL/bin"; ln -sfn "$CSS/hl2" "$CL/hl2"
  for f in "$CSS"/platform/*; do ln -sfn "$f" "$CL/platform/$(basename "$f")"; done
  for f in "$CSS"/cstrike/cstrike_pak*.vpk "$CSS"/cstrike/{bin,resource,media}; do ln -sfn "$f" "$CL/cstrike/$(basename "$f")"; done
  cp -f "$CSS/cstrike_linux64" "$CL/"; cp -f "$CSS"/cstrike/{gameinfo.txt,steam.inf} "$CL/cstrike/"; echo 240 > "$CL/steam_appid.txt"
  cp -n "$CSS/cstrike/cfg/config_default.cfg" "$CL/cstrike/cfg/" 2>/dev/null
  cp -f "$MAPDIR/build/$NAME.bsp" "$CL/cstrike/maps/"; [ -f "$MAPDIR/build/$NAME.nav" ] && cp -f "$MAPDIR/build/$NAME.nav" "$CL/cstrike/maps/"
  python3 "$MAPDIR/tools/rcon.py" --pw; ( umask 077; echo "rcon_password \"$(cat "$MAPDIR/tools/.rcon_pw")\"" > "$CL/cstrike/cfg/rcon_local.cfg" )
  cd "$CL" || exit 1
  LD_LIBRARY_PATH="$CL/bin/linux64:${LD_LIBRARY_PATH:-}" setsid nohup nice -n 10 bwrap --dev-bind / / --tmpfs /tmp --bind /tmp/.X11-unix /tmp/.X11-unix ./cstrike_linux64 -game cstrike -insecure -novid -windowed -noborder -w 1280 -h 720 -console -usercon \
    -condebug -conclearlog -nojoy +hostport 27065 +clientport 27066 +tv_port 27067 +exec rcon_local.cfg +net_start +sv_lan 1 +volume 0 "$@" > client.out 2>&1 < /dev/null &
  echo $! > "$PIDF"
  for _ in $(seq 60); do sleep 1; python3 "$MAPDIR/tools/rcon.py" "echo up" 2>/dev/null | grep -q up && { echo "client up, pid $(cat "$PIDF")"; exit 0; }; alive || break; done
  echo "client did not answer"; tail -15 "$CL/client.out"; exit 1 ;;
 stop) alive && { timeout 5 python3 "$MAPDIR/tools/rcon.py" quit >/dev/null 2>&1; for _ in $(seq 16); do alive || break; sleep .5; done; alive && { pkill -P "$(cat "$PIDF")"; kill "$(cat "$PIDF")"; }; }; rm -f "$PIDF"; echo stopped ;;
 *) alive && ps -o pid,etime,%cpu,rss -p "$(cat "$PIDF")" || echo "not running" ;;
esac
