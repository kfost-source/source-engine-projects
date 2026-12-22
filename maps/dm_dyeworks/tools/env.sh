# source this: private SDK folder + Proton prefix. Nothing is written to the CS:S install.
MAPDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME=dm_dyeworks
export STEAM_ROOT="$HOME/.steam/debian-installation"
CSS="$STEAM_ROOT/steamapps/common/Counter-Strike Source"
export PROTON="$STEAM_ROOT/steamapps/common/Proton 11.0"
SDK="$MAPDIR/.work/sdk"
export STEAM_COMPAT_DATA_PATH="$MAPDIR/.work/pfx" STEAM_COMPAT_CLIENT_INSTALL_PATH="$STEAM_ROOT" WINEDEBUG=-all SteamAppId=240
winpath(){ echo "Z:$(realpath -s "$1" | sed 's#/#\\#g')"; }
runtool(){ local t="$1"; shift; nice -n 19 "$PROTON/proton" run "$SDK/bin/x64/$t.exe" "$@"; }
setup_sdk(){
  mkdir -p "$SDK/cstrike" "$STEAM_COMPAT_DATA_PATH"
  ln -sfn "$STEAM_ROOT/steamrt64/steamapps/content/app_240/depot_232331/bin" "$SDK/bin"
  ln -sfn "$CSS/hl2" "$SDK/hl2"; ln -sfn "$CSS/platform" "$SDK/platform"
  cp -f "$CSS/cstrike/gameinfo.txt" "$SDK/cstrike/"
  local f; for f in "$CSS"/cstrike/cstrike_pak*.vpk; do ln -sfn "$f" "$SDK/cstrike/$(basename "$f")"; done
  ln -sfn "$MAPDIR/materials" "$SDK/cstrike/materials"
}
