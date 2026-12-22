#!/usr/bin/env bash
# tunep.sh NAME PER_SERVER [speed] [match.py args]   the same bot match on three servers at once, then one pace report.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"; N="$1"; C="$2"; X="${3:-4}"; shift 3 || shift $#; T="$REPO/tools"; D="$BUILD/stats"; mkdir -p "$D"; rm -f "$D/$N"[abc]_*.csv
"$T/build_plugins.sh" >/dev/null || exit 1; "$T/errors.sh" mark
i=0; for P in 27016 27017 27018; do cores=$((i * 2)),$((i * 2 + 1)); s=$(echo abc | cut -c$((i + 1))); i=$((i + 1))
  ( export PORT=$P CORES=$cores; "$T/server.sh" start "${MAPNAME:-$MAP}" >/dev/null 2>&1; "$T/tune.sh" "$N$s" "$C" "$X" "$@" >"$D/$N$s.log" 2>&1; "$T/server.sh" stop >/dev/null ) & done; wait
grep -h "match game" "$D/$N"[abc].log | sort | uniq -c | head; python3 "$T/pace.py" "$D/$N"[abc]_*.csv --map "$BUILD/shots/pace_$N.png"; "$T/errors.sh" 6
