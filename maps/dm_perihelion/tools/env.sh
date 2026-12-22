# Source this. Paths shared by every script, plus Proton wrappers for Valve's Windows compile tools.
# Everything can be overridden from the environment.
# REPO is this map's own folder, maps/dm_perihelion.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export REPO
export WORK="${WORK:-$(cd "$REPO/../../.." && pwd)}"      # the folder that holds this Git repository, with sdk/, srv/ and client/ beside it
export STEAM_ROOT="${STEAM_ROOT:-$HOME/.steam/debian-installation}"
export CSS_CLIENT="${CSS_CLIENT:-$STEAM_ROOT/steamapps/common/Counter-Strike Source}"
export SDK_DEPOT="${SDK_DEPOT:-$STEAM_ROOT/steamrt64/steamapps/content/app_240/depot_232331}"
export PROTON="${PROTON:-$STEAM_ROOT/steamapps/common/Proton 11.0}"
export SRCDS="${SRCDS:-$WORK/srv/css}"
export SDK="$WORK/sdk"
export BUILD="$REPO/build"
export STEAM_COMPAT_DATA_PATH="$SDK/pfx"
export STEAM_COMPAT_CLIENT_INSTALL_PATH="$STEAM_ROOT"
export WINEDEBUG=-all
export SteamAppId=240
MAP=dm_perihelion

# P: is mapped to $WORK so paths stay far below Windows' 260 character limit.
winpath(){ local p; p="$(realpath -s "$1")"; echo "P:${p#"$WORK"}" | tr / '\\'; }
runtool(){ local t="$1"; shift; "$PROTON/proton" run "$(winpath "$SDK/bin/x64/$t.exe")" "$@"; }

# A private mod folder for the compilers: stock content is linked in read-only fashion,
# custom content comes from the repo, and nothing is ever written to the CS:S install.
setup_sdk(){
  mkdir -p "$SDK/cstrike/maps" "$STEAM_COMPAT_DATA_PATH" "$BUILD"
  ln -sfn "$SDK_DEPOT/bin" "$SDK/bin"
  ln -sfn "$CSS_CLIENT/hl2" "$SDK/hl2"
  ln -sfn "$CSS_CLIENT/platform" "$SDK/platform"
  cp -f "$CSS_CLIENT/cstrike/gameinfo.txt" "$SDK/cstrike/gameinfo.txt"
  local f; for f in "$CSS_CLIENT"/cstrike/cstrike_pak*.vpk; do ln -sfn "$f" "$SDK/cstrike/$(basename "$f")"; done
  ln -sfn "$REPO/materials" "$SDK/cstrike/materials"
  ln -sfn "$REPO/models" "$SDK/cstrike/models"
  if [ ! -d "$STEAM_COMPAT_DATA_PATH/pfx/dosdevices" ]; then
    "$PROTON/proton" run cmd /c exit >/dev/null 2>&1 || true
  fi
  ln -sfn "$WORK" "$STEAM_COMPAT_DATA_PATH/pfx/dosdevices/p:"
}
# The engine ignores packets from 127.0.0.1, so local clients join through the LAN address.
lan_ip(){ ip -4 route get 1.1.1.1 2>/dev/null | grep -oP 'src \K\S+'; }
