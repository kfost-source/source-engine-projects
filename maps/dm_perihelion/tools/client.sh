#!/usr/bin/env bash
# Windowed test client that never touches the real CS:S install.
# It runs from a private folder: binaries and stock VPKs are links, while cfg, maps, downloads and
# screenshots are its own, so the player's settings and saved video mode stay as they are.
#   tools/client.sh start [+console args] | stop | status | log
set -u
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
CL="$WORK/client"; PIDF="$CL/client.pid"; LOG="$CL/client.out"
W="${W:-1280}"; H="${H:-720}"; CPORT="${CPORT:-27025}"
alive(){ [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
setup(){
  mkdir -p "$CL/cstrike/cfg" "$CL/cstrike/maps" "$CL/cstrike/custom" "$CL/platform"
  local f
  for f in bin hl2; do ln -sfn "$CSS_CLIENT/$f" "$CL/$f"; done
  for f in "$CSS_CLIENT"/platform/*; do ln -sfn "$f" "$CL/platform/$(basename "$f")"; done
  cp -f "$CSS_CLIENT/cstrike_linux64" "$CL/"; echo 240 > "$CL/steam_appid.txt"
  for f in "$CSS_CLIENT"/cstrike/cstrike_pak*.vpk "$CSS_CLIENT"/cstrike/bin "$CSS_CLIENT"/cstrike/resource "$CSS_CLIENT"/cstrike/media; do ln -sfn "$f" "$CL/cstrike/$(basename "$f")"; done
  cp -f "$CSS_CLIENT"/cstrike/{gameinfo.txt,steam.inf} "$CL/cstrike/"
  for f in "$CSS_CLIENT"/cstrike/maps/*.bsp; do [ "$(basename "$f")" = "$MAP.bsp" ] || ln -sfn "$f" "$CL/cstrike/maps/$(basename "$f")"; done
  cp -n "$CSS_CLIENT/cstrike/cfg/config_default.cfg" "$CL/cstrike/cfg/" 2>/dev/null
  ( umask 077; echo "rcon_password \"$(cat "$REPO/tools/.rcon_pw")\"" > "$CL/cstrike/cfg/rcon_local.cfg" )
}
case "${1:-}" in
  start) shift; alive && { echo "already running"; exit 1; }
    setup; cd "$CL" || exit 1
    LD_LIBRARY_PATH="$CL/bin/linux64:${LD_LIBRARY_PATH:-}" SteamAppId=240 setsid nohup taskset -c 2-5 ./cstrike_linux64 -game cstrike -insecure -nobreakpad -nominidumps -novid -windowed -noborder \
      -w "$W" -h "$H" -console -usercon -condebug -conclearlog -nojoy +hostport "$CPORT" +exec rcon_local.cfg +net_start +sv_lan 1 +volume 0 +fps_max 60 "$@" > "$LOG" 2>&1 < /dev/null &
    echo $! > "$PIDF"
    PORT="$CPORT" python3 -c "import sys; sys.path.insert(0,'$REPO/tools'); import rcon; rcon.wait(limit=${BOOT_LIMIT:-90})" && echo "client up, pid $(cat "$PIDF")" || { tail -20 "$LOG"; exit 1; } ;;
  stop) alive && { PORT="$CPORT" timeout 5 python3 "$REPO/tools/rcon.py" quit >/dev/null 2>&1; for _ in $(seq 20); do alive || break; sleep 0.5; done; alive && kill "$(cat "$PIDF")"; }; rm -f "$PIDF"; echo stopped ;;
  status) alive && ps -o pid,etime,%cpu,rss -p "$(cat "$PIDF")" || echo "not running" ;;
  log) tail -n "${2:-40}" "$CL/cstrike/console.log" ;;
esac
