#!/usr/bin/env bash
# tune.sh NAME MATCHES [speed] [match.py args]   bot matches at raised game speed, then the pace report.
# SWAP=1: every bot changes sides after each match.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"; N="$1"; C="$2"; X="${3:-4}"; shift 3 || shift $#
D="$BUILD/stats"; mkdir -p "$D"; rm -f "$D/${N}"_*.csv; R="$REPO/tools/rcon.py"; L="$SRCDS/cstrike/addons/sourcemod/logs/ph_stats_${PORT:-27015}.csv"
python3 "$REPO/tools/match.py" "$@" || exit 1
"$R" "sv_cheats 1; host_timescale $X" >/dev/null
for i in $(seq "$C"); do
  [ "$i" = 1 ] || { "$R" "ph_stats 0; ph_stats 1; ${SWAP:+pt_swap; }ph_start" >/dev/null; sleep 1; }
  w0=$(date +%s.%N); g0=$(awk -F, '/,M,/{print $1; exit}' "$L"); until grep -q ',E,' "$L"; do sleep 0.5; done
  sleep 0.3; cp "$L" "$D/${N}_$i.csv"; awk -F, -v w0="$w0" -v w1="$(date +%s.%N)" -v x="$X" '/,M,/{a=$1} {b=$1} END{printf "match game time %.0f s in %.0f s real\n", b-a, w1-w0}' "$L"
done
"$R" "host_timescale 1; sv_cheats 0; ph_stats 0" >/dev/null
python3 "$REPO/tools/pace.py" "$D/$N"_*.csv --map "$BUILD/shots/pace_$N.png"; "$REPO/tools/errors.sh" 6
