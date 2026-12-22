# Test record

Every figure here was measured on one machine: 6 core i5-8400, 7 GB of memory, GTX 1060 3 GB, Ubuntu 26.04. Server: Counter-Strike: Source dedicated server (app 232330, 32-bit), 66.67 ticks per second, `-insecure`.
A box is ticked only when the test was run and passed. Unticked items say why.
Bot matches for the pace figures run at four times normal speed on three servers at once; times are in game seconds.

## Platform and baseline (Phase 0)

| Check | Result |
|---|---|
| Compile tools through Proton, one-room map | built and loaded |
| `meta list`, `sm version` | MetaMod:Source 1.12, SourceMod 1.12, 32-bit |
| 50 bots on de_dust2, no mod | tick mean 9.16 ms, p50 9.22, p95 11.62, p99 13.10, longest 135.70; 60.7 % of one core; 66.66 ticks per second; 232 MB; 486 edicts |

## Layout measurements

Measured by tracing player hulls and bullet lines between every standing point in the nav mesh (`tools/los.sh`, `tools/headroom.py`, `tools/navstat.py`).

| Target | Result |
|---|---|
| Travel to the centre within 5 % for both teams | 4.36 s from the garden, 4.50 s from the yard: 3 % apart |
| No upper window or roof can hit a player in a spawn area | 0 open lines of 135,315 to the garden and 128,340 to the yard |
| No sightline between the spawn areas | 0 open lines of 8,924 |
| Most fights at 300 to 900 units | 56 % of open lines are in that range, median 506 |
| One sightline of about 1500 units | 99 % are under 1,462. A few slivers are longer, the longest 2,003, so this target is slightly missed |
| Stairs can be walked upright | yes on both, no crouch-only stretch |

## Plain local game, no mod (map script)

Run in a separate copy of the game client, 1 player and 11 bots.

| Check | Result |
|---|---|
| Respawn delay on the shipped build, 38 bots and 4 player deaths | bots 2.93 to 2.95 s, player 3.01 s |
| Everyone alive has a main weapon | yes in every sample |
| A gun picked up is kept after dying | yes (AWP) |
| Buying as a player, both teams | rifles, pistols and grenades bought at the start, straight after respawning away from the spawn area, and 107 s into the round |
| Money | $16,000 after each respawn |
| Entities after several minutes | about 180 to 200, not growing |
| Script errors | none |
| Round setting after starting another map, and after leaving to the menu | back to 0 both times |
| Under the server mod | script inactive, match runs normally |
