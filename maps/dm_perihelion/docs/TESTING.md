# Test record

Every figure here was measured on one machine: 6 core i5-8400, 7 GB of memory, GTX 1060 3 GB, Ubuntu 26.04. Server: Counter-Strike: Source dedicated server (app 232330, 32-bit), 66.67 ticks per second, `-insecure`.
A box is ticked only when the test was run and passed. Unticked items say why.
Bot matches for the pace figures run at four times normal speed on two or three servers at once; times are in game seconds.
These figures come from earlier builds of the same two days, everything else from the final one: the killcam by weapon and the four deaths at once, the HUD pictures, the frame rate from 41 viewpoints, stair headroom, the distance between lanes, the sightline check between the two spawn areas, the plain local game, the roster series and the bot behaviour table.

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
| Travel to the centre within 5 % for both teams | Near side of the car: 4.27 s from the garden, 4.40 s from the yard, 3.0 % apart. Into the middle of the car: 4.51 s and 4.68 s, 3.8 % apart |
| No upper window or roof can hit a player in a spawn area | 0 open lines of 5,580,036 to the garden and 5,386,788 to the yard, tested every 16 units for crouching, standing and jumping shooters (`tools/sightfine.py`). An earlier version of this table also said 0, from points 48 units apart; the fine test then found 12 thin lines into the garden and 128 into the yard, which are now closed |
| No sightline between the spawn areas | 0 open lines of 8,170 |
| Most fights at 300 to 900 units | 59 % of open lines are in that range, median 509, nine in ten under 1,001 |
| One sightline of about 1500 units | 99 % are under 1,458. A few slivers are longer, the longest 2,144, so this target is slightly missed |
| Stairs can be walked upright | yes on both, no crouch-only stretch |
| No lane more than 2 s from another | Met next to the plaza: from the deck or the alley, 90 % of positions reach it within 1.7 s (median 0.8 s). Not met between the two outer lanes: deck to alley takes 4.0 s, alley to deck 4.4 s (medians), because the plaza lies between them |

## Final build

| Check | Result |
|---|---|
| Compile | `vbsp`, `vvis` full, `vrad -final -both`: no leak, 25.1 MB before and 25.8 MB after the reflections were baked |
| Reflections | 28 cubemaps, LDR and HDR |
| Crash sweep: the real client looks in eight directions from 235 places on both layouts | 1,880 views, 0 crashes |
| `./deploy.sh`, then `./launch.sh tdm`, `dom`, `hp`, `50bots` and `stop` | each starts the right mode: 6 v 6 on the small layout three times, 25 v 25 on the large one |
| Monorail finale, filmed at the end of a match | the car powers up, lifts, rights itself, looks round the plaza with its lights and leaves through the tunnel (`docs/screenshots/finale.jpg`) |

### Every room, on foot

`tools/roomwalk.py`: the real client is placed outside each opening and walks through it with its own keys, once inwards and once outwards.

| Room | Ways in walked | Ways out walked |
|---|---|---|
| Lodge down: lobby | 3 | 4 |
| Lodge down: laundry | 4 | 4 |
| Lodge down: guest room 1 | 2 | 2 |
| Lodge down: guest room 2 | 3 | 3 |
| Lodge up: manager's flat | 2 | 2 |
| Lodge up: guest room 3 | 2 | 2 |
| Lodge up: guest room 4 | 3 | 3 |
| Lodge up: guest room 5 | 2 | 2 |
| Diner down: dining room | 5 | 5 |
| Diner down: kitchen | 4 | 4 |
| Diner down: garage | 4 | 4 |
| Diner up: lounge | 2 | 2 |
| Diner up: storeroom | 3 | 3 |
| Diner up: parts loft | 2 | 2 |

| Climb that bots do not use | Result |
|---|---|
| Ice machine and drinks machine to the lodge walkway | done |
| Garage ladder to the parts loft and lounge catwalk | done |
| Car lift to the parts loft | done |

Found and fixed on the way: a parapet closed the top of the garage ladder, a sofa stood against the walkway door of the manager's flat, and the kitchen's door to the yard led into a 78 wide corridor, where most jammed bots were found. The corridor is now 126 wide, the squeeze behind the door 84 instead of 54, and the way out into the yard 117 instead of 62.

The car lift failed this test after it had been passed too generously, with three tries allowed: anyone on its front third touched the parts loft with their head, and the lift went up and down without arriving. It now stands clear of the loft and doesn't turn back when touched. A player rode it from six of eight places on the platform; on the outermost two units it waits below the edge until they step in. Someone standing underneath isn't hurt and can walk out.

### Bot map and the monorail car

The game's nav generator walks straight through brushes that can be toggled, so the first bot maps ignored the car: bots tried to walk through its hull and never went inside. `tools/nav.sh` now makes the car solid while the mesh is generated.

| | Before | After |
|---|---|---|
| Sampled floor points inside the car's hull that the mesh called walkable | 288 of 853 | 0 of 489 |
| Nav areas inside the car | 0 | 17 |
| Nav areas on its roof | 2 | 19 |

A second fault: the generator also drew links for drops and climbs that no player can make, such as from the parts loft through its parapet into the garage. Bots followed them and stood at the edge.
`tools/navlinks.py` now tries every drop and climb in the running map with a player-sized hull. 24 of 381 were impossible or nearly so and are removed, and every room and area can still be reached. It also removes links into places a bot could enter but not leave: two narrow gaps beside the car.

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

## Player functions, with a real client

`tools/humantest.py 100`: one player on the test client, 11 bots.

| Check | Result |
|---|---|
| Join a running match | spawned |
| Loadout menu | Galil, USP and flashbang chosen, given at the next spawn |
| Loadout remembered after leaving and coming back | yes |
| Killcam plays by itself | camera on from 0.05 to 2.85 s after death |
| `+use` ends it early | camera off at 1.04 s, respawn still at 2.999 s |
| Spawn editor adds, deletes and saves | 55, then 56, then 55 core points in the file |
| 100 respawns, each 3.0 s +- 0.1 | 100 respawns, 3.000 s each |
| Mode vote | the next match ran in the voted mode |
| Map vote | loaded the voted map. It has no zones, so the plugin played Team Deathmatch there and kept the voted mode for later |

### Killcam, protection and bots, with a real client

`tools/livetest.py edge` and `rules`.

| Check | Result |
|---|---|
| The killer leaves the server during the replay | the replay runs on, then own eyes back, no ghosts left, respawn at 3.0 s |
| The match ends during the replay | camera and ghosts gone at once; the next match starts normally |
| Gunshots of the last seconds are heard again | yes, counted in the client's own sound log |
| A killing blow just after a respawn, and 1.8 s after | no damage, then dead |
| A killing blow 1.27 s after a respawn, without and with firing first | no damage, then dead: firing ends the protection |
| Fill mode with 12 places | 11 bots with one person, 12 when the person leaves, 11 again on return |
| 38 bots added in mid-match | each spawned 0.51 s after joining (measured for the 37 that took unused slots), teams 25 v 25 |
| Difficulty changed to 0, 3 and 2 in mid-match | all bots replaced and playing each time |
| A bot kicked by name | replaced, the count goes back to `ph_bots` |

Found and fixed on the way: the first trigger press after each respawn was swallowed, because the plugin chose the rifle through the game's weapon list. A press now reaches the server within 0.04 s. Movement keys were never affected.

### Killcam by weapon

`tools/kctest.py` stages a bot, a weapon and a distance, and photographs the replay. Pictures: `docs/screenshots/killcam_*.jpg`.

| Kill | Result |
|---|---|
| Rifle (AK-47, M4A1) | killer's view and gun, victim's ghost where the player stood, ends on the kill |
| Sniper (AWP) | the same, including the zoom through the scope for the shot |
| Knife | the same, at arm's length |
| Grenade, thrower already dead | the thrower's view of the throw, shown with 0 HP |
| Four deaths on one tick | four respawns on time |

Fixed on the way: the near edge of the view cut into large guns. The gun is now drawn 2.5 times larger and further away, which looks the same and is no longer cut (`ph_killcam_gun_size`).

### 50 bots and a person

`tools/livetest.py crowd 6 10`: the real client plays for 6 minutes at 1920 x 1080, then leaves the server for 10.

| Check | Result |
|---|---|
| 50 bots stay with a person connected | 26 v 25 with the person counted |
| Server while the person plays | 66.66 ticks per second, 10 gaps over 22 ms in 6 minutes, the longest 65 ms, at most 484 edicts |
| The person's respawns and killcams | 1 respawn at 3.000 s with its killcam; 5 of each in an earlier run |
| Client frame rate, playing | median 207, lowest tenth under 142, lowest single reading 47. An earlier run with more fighting: 163, 94 and 21 |
| Client frame rate during a killcam | median 282, lowest 278 in the one killcam; 286 and 200 over the five of the earlier run |
| Client frame rate from 41 viewpoints with the 50 bots fighting (`tools/viewfps.py`) | median 162, slowest view 90 (the truck lot, looking across the whole map) |
| After the person leaves | the engine drops all bots; all 50 are back after 0.9 s |
| 10 minutes with nobody connected | 794 respawns, 2.999 to 3.000 s, no rescues |

The frame limit was raised to 300 for this. Readings come from the client's `stats` command; in a spot check it gave 183 to 259 while the on-screen counter showed 286, so it does not flatter.

## Objective rules

`tools/modetest.py dom` and `hp`, with bots placed in the zones by a test command.

| Domination | Result |
|---|---|
| Neutral zone, one player | 10.13 s |
| Two players, four players | 6.75 s, 4.99 s (the cap is twice the speed) |
| Contested | progress frozen, owner unchanged |
| Enemy zone | neutralised in 6.08 s, then captured in 10.12 s |
| Points per 5 s with two zones, one zone | 1.98, 0.99 |
| Score limit ends the match | yes |

| Hardpoint | Result |
|---|---|
| Points per second held, contested | 0.99, 0 |
| Order | Monorail, Diner, Pool deck, Lodge lobby, Service alley, Monorail |
| Time between moves, set to 14 s for the test | 14.02 s |
| Score limit ends the match | yes |

## Pace, 6v6 Team Deathmatch

12 bot matches on the final build: 62.8 minutes, 1,699 kills (`tools/tune.sh`, then `tools/pace.py`). Hard bots. The last column adds two series of 12 from the two builds before it, 36 matches and 185 minutes in all, to show how much a series varies.

| Target | Final build | | All 36 matches |
|---|---|---|---|
| Median time to first enemy sighting under 5 s | 3.39 s | met | 3.28 s |
| Median life 15 to 25 s | 20.11 s | met | 19.29 s |
| Spawn sides flip at least every 90 s | one flip every 43 s over both teams, 87 s for each team | met | 46 s, 92 s |
| No position above 12 % of kills | 2.8 % | met | 3.0 % |
| Each lane 25 to 45 % of traffic | deck 28, plaza 44, alley 28 % | met | 28, 44, 29 % |
| 200 spawns, under 2 % in enemy view | 1,669 respawns, 0.0 % | met | 5,012, 0.0 % |
| Respawn delay 3.0 s +- 0.1 | 2.999 to 3.000 s | met | the same |
| Overlapping spawns, watchdog rescues | 0, 0 | met | 0, 0 |
| No bot in one spot for over 10 s | 9 stays of 10 s or more, the longest 14 s, 0.3 % of bot time | narrowly missed | 21 stays |

Over the 36 matches the lodge won 16 and the diner 20, with 2,556 kills to 2,537.

## 50 bots for 30 minutes in each mode

`tools/soak.py`, large layout, final build, nobody connected. Two servers ran side by side on two cores each. Hardpoint was run twice: the first run logged one overlapping spawn, see below.

| | Team Deathmatch | Domination | Hardpoint | Hardpoint again |
|---|---|---|---|---|
| Ticks per second, slowest minute | 66.66, 66.66 | 66.66, 66.66 | 66.66, 66.66 | 66.66, 66.66 |
| Tick time, mean | 9.45 ms | 9.62 ms | 9.51 ms | 9.44 ms |
| Tick time, 99th percentile of the worst minute | 25.3 ms | 26.2 ms | 25.1 ms | 25.2 ms |
| Longest stretch of work without a rest | 190 ms | 214 ms | 162 ms | 165 ms |
| Gaps over 50 ms between ticks | 6, longest 55 ms | 4, longest 74 ms | 3, longest 55 ms | 7, longest 60 ms |
| Main thread, mean and busiest minute | 63 %, 69 % | 64 %, 69 % | 63 %, 70 % | 63 %, 69 % |
| Memory, first and last minute | 234.3, 235.7 MB | 234.5, 235.8 MB | 234.4, 235.7 MB | 235.0, 236.4 MB |
| Edicts, lowest to highest (first, last) | 445 to 469 (460, 464) | 451 to 467 (457, 456) | 450 to 471 (460, 453) | 449 to 466 (454, 455) |
| Plugin handles | 16 to 51 | 17 to 43 | 16 to 43 | 18 to 44 |
| Teams, smallest seen | 25 v 25, 25 | 25 v 25, 25 | 25 v 25, 25 | 25 v 25, 25 |
| Respawns after a death | 2,614 | 2,738 | 2,956 | 2,859 |
| Delay | 2.999 to 3.000 s | 2.999 to 3.000 s | 2.999 to 3.000 s | 2.999 to 3.000 s |
| Watchdog rescues | 0 | 0 | 0 | 0 |
| Spawns in enemy view | 23 of 2,914 | 17 of 2,938 | 28 of 3,156 | 19 of 3,059 |
| Overlapping spawns | 0 | 0 | 1, probably a false alarm | 0 |
| Stuck bots moved to another spawn point | 14 | 29 | 26 | 24 |
| Stays of 10 s or more in one spot | 21, longest 14 s | 32, longest 18 s | 21, longest 15 s | 24, longest 21 s |

* **Longest stretch of work.** This is the server's main thread working without a rest, and it can span several ticks. The gap row shows what a player could notice. 17 of those 20 gaps fell on a change of match, when all 50 players are placed at once.
* **The overlapping spawn.** The check compared positions as if everyone stood upright. The only teammate near enough was jumping below the parts loft, with its floor between them, and the spawn picker itself refuses a point where a player's body would touch another. The check now uses each player's real height and logs who was involved. The second run found none, which fits but doesn't prove it.
* **Standing still.** 74 stays of 10 s or more in the first three runs, about one per hour of bot play; the target was none. They are scattered, with the most behind the diner's kitchen. Widening that exit brought the total down from 116.
* **Every floor is used.** In each run all 50 bots went into the ground floor of both buildings, 33 to 46 went upstairs in the lodge and 39 to 49 upstairs in the diner.
* **Radar message.** With about 50 players alive at once, the server log fills with `Refusing to send user message UpdateRadar of 256 bytes`: about two lines a second. The game's own radar update is one byte over the engine's limit and is dropped. It also happens with the plugin unloaded, and not with 40 bots.
## Is the map fair, or were the bots?

One early series ended 12 to 0 for the diner side, usually by nearly 2 to 1. The cause was the bot roster: it mixed beginners with experts and offered all of them at every difficulty, so one team could draw much stronger bots and keep them. It also meant that `ph_bot_difficulty` did nothing.
Each difficulty now has its own 64 bots of similar skill, and the plugin trades a few between the teams after each match.

| Series, 6v6 | Kills by side, lodge : diner | |
|---|---|---|
| Old roster, 12 matches | 465 : 900 | the same 12 bots all the way through |
| New roster, 12 matches, sides swapped after each match, no trading | 853 : 843 | the map favours neither side |
| New roster, 12 matches, with trading | 830 : 863 | 5 wins to 7, on average 9 kills apart |

## Bot behaviour

Inputs of 12 bots, about 31 minutes of bot time for each kind: stock, and with the human-like layer (`pt_habits`).

| In a fight | Stock | Layer |
|---|---|---|
| Standing still | 62 % | 36 % |
| Changes of strafe direction per minute | 12.7 | 44.4 |
| Shots fired while moving | 33 % | 53 % |

Layer against stock, 6v6 with sides swapped: 243 kills to 250, so the layer does not change how strong they are.

## A crash found and fixed

The first final-quality build crashed the client when the view crossed the three wrecked hatchbacks in the motel's back court, for example from the west window of a ground-floor guest room.
`vrad -StaticPropLighting` writes light files with no mesh in them for `car001a_hatchback`, and the client crashes on drawing the prop.

| Build | Crashes |
|---|---|
| Cars with baked prop light | 5 in 6 starts |
| Cars with `disablevertexlighting` | 0 in 6 starts |

The same fault had stopped `buildcubemaps`, which now finishes in LDR and HDR. `tools/checkbsp.py` refuses a map with such a file, and `tools/build_map.sh` runs it on every build.

## Checklist

**Pace, 6v6 Team Deathmatch**

* [x] Median time from spawn to first enemy sighting under 5 s
* [x] Median life 15 to 25 s
* [x] Spawn sides flip at least once every 90 s
* [x] No single position above 12 % of kills
* [x] Each lane carries 25 to 45 % of traffic

**Bots and the 50-bot match**

* [x] 50 bots join and stay, 25 v 25, with a person connected as well
* [x] 500 bot respawns, each 3.0 s +- 0.1, no watchdog rescues
* [x] Bots keep respawning for 10 minutes with nobody connected
* [ ] No bot stuck or idle for more than 10 s: about one stay per hour of bot play, the longest 21 s. No chokepoint stayed jammed
* [x] Under 10 % of spawns in enemy view
* [ ] No overlapping spawns: one was logged in the 12,067 spawns of the four long runs, probably a false alarm; none in 5,012 respawns at 6v6
* [x] 30 minutes in each mode at full tick rate, with load and memory reported and no leak
* [x] Client frame rate and killcam during the 50-bot match

**Functions**

* [ ] Map loads clean, with no leaks, missing content or console errors: no leaks and nothing missing, but the game's radar message fills the server log at about 50 players
* [ ] Travel times and sightlines against the layout targets: all measured. Missed: the outer lanes are 4 s apart instead of 2, and a few thin sightlines reach 2,144 units instead of about 1,500
* [x] Every room on both floors entered and left by at least two ways by a real client, every floor used by bots
* [x] No upper window or roof can hit a player in a spawn area
* [x] 100 human respawns, each 3.0 s +- 0.1
* [x] 200 spawns at 6v6, under 2 % in enemy view
* [x] Killcam for rifle, sniper, knife and grenade kills, and four deaths at once
* [x] Capture, contest, neutralise, rotate, score and win in each mode
* [x] Screenshots of each lane, the outer ring, both floors of both buildings, both spawn areas, every mode's HUD and the killcam

**Built differently from the plan, or left out**

* No areaportals or hint brushes. Without them the client still holds a median of 160 to 200 frames per second with 50 bots.
* The gun is on the left in a killcam. The game mirrors its first-person guns itself, and a mirrored copy is drawn inside out.
* "Real client" means the real game played by a script. No person has played a full match on it yet, so how it feels to play is untested.
