# dm_perihelion

An original close-quarters map for Counter-Strike: Source and a server-side arcade mod to play on it.
A faded space-age roadside stop at golden hour: the Perihelion motor lodge and the Apogee diner overlook a sunken plaza with a stalled monorail car across the middle.

Continuous play with 3 second respawns, a killcam from the killer's own view, a loadout menu, bots that never stop playing, and three modes: Team Deathmatch, Domination and Hardpoint.
Players need nothing but the map, which the server sends them. Nothing on the client is changed.

![The monorail car lifts off over the plaza at the end of a match](docs/screenshots/finale.jpg)

Tested in the running game with up to 50 bots and one real game client played by a script: [docs/TESTING.md](docs/TESTING.md) has every measurement, including the few targets that were missed. More pictures are in [docs/screenshots](docs/screenshots).

The finished map and plugin are under [Releases](https://github.com/kfost-source/source-engine-projects/releases), so you only need to build it to change it.

## Quick start

| To do this | Run |
|---|---|
| Build everything from source into `dist/` | `./build.sh` (final light; `--fast` for a quick look) |
| Copy it to the test server | `./deploy.sh` |
| Copy it to another server | `./deploy.sh /path/to/server/cstrike` |
| Copy the finished map into your own game | `./deploy.sh --client` |
| Start 6v6 Team Deathmatch | `./launch.sh tdm` |
| Start 6v6 Domination | `./launch.sh dom` |
| Start 6v6 Hardpoint | `./launch.sh hp` |
| Start the 50-bot match | `./launch.sh 50bots` |
| Stop | `./launch.sh stop` |

Add `--client` to a launch command to open a windowed test client that joins by itself. It runs from its own folder, so your game's settings stay as they are.

## Playing it in the ordinary game, without the mod

Pick `dm_perihelion` under *Create Server*. The map itself (`mapsrc/ph_local.nut`, packed inside it) then plays as a deathmatch: everyone respawns 3 seconds after dying at a point out of enemy sight, with a gun, spare rounds and armour. You keep the last gun you carried, bots draw a new one, and rounds don't end.
The buy menu works anywhere in the main area for both teams, at any time, and every respawn fills your money to $16,000. The clock counts down from 60 minutes and has no effect.
Bots there are the game's own. The human-like bots, killcam, loadout menu, three modes and outer ring need the server mod. The script does nothing on a dedicated server.

To stop rounds from ending, the map turns on `mp_ignore_round_win_conditions` and turns it off again when you leave or start another map. Only the console command `changelevel` skips that: if rounds then never end on the next map, set it to 0 or restart the game.

## Installing on a server

1. A Counter-Strike: Source dedicated server (app 232330) with MetaMod:Source and SourceMod 1.12. Use the 32-bit server: the plugin reads three nav mesh offsets that were checked only there, and SourceMod's fast code generator is 32-bit.
2. Unpack the release over the server's `cstrike` folder. If you built it yourself, `./deploy.sh /path/to/server/cstrike` does the same.
3. Start it with `-maxplayers 64 +map dm_perihelion`. Test servers here run with `-insecure +sv_lan 1`.

The plugin works on any map. Without a config for the map it uses the map's own spawn points and plays Team Deathmatch; add zones with the editor to get the other modes.

## Joining

Open the game's console and type `connect <server address>:27015`. `./launch.sh` prints the line to use.
On the same computer use the network address it prints, not `127.0.0.1`: this build of the engine ignores packets from there.

In the game: `!guns` (or `sm_guns` in the console) opens the loadout menu, and `+use` skips the killcam. Skipping never shortens the 3 seconds.

## Admin commands

| Command | What it does |
|---|---|
| `ph_start [tdm\|dom\|hp] [auto\|small\|large]` | start a new match now |
| `ph_end` | end the match, with the finale and the vote |
| `ph_setbots <0-50> [difficulty 0-3] [fill 0\|1]` | number of bots. With fill on, a bot leaves for every person who joins |
| `ph_edit` | the spawn and zone editor |
| `ph_kc`, `ph_perf`, `ph_zones` | state, timing and zones, in the server console |

## How the bots play

The game's own bots still find their way, see, aim and shoot. A layer on top (`scripting/perihelion/human.sp`) changes how they move and what they decide, so they don't all play alike:

* **Temperaments.** Each bot is a rusher, flanker, anchor, marksman or roamer for as long as it stays. That sets how it fights, when it loses its nerve and which weapons it prefers, and its mood varies a little every life.
* **Moving in a fight.** They strafe with uneven rhythm, step out and stop to shoot, crouch, push in, back off or jump, depending on range, weapon and health. Stock bots mostly stand still.
* **Losing sight of someone.** They peek and shuffle at the corner, then chase, come round from the side or hold the angle. Stock bots freeze and stare.
* **Reacting.** Nearby shots make them look round, a little late and not quite at the right spot. A hurt bot may break off for a second or two. Some go back for whoever killed them; flankers avoid the way that got them killed.
* **Choosing where to go.** Each life has its own taste in routes. Some go along with the nearest teammate, people included, and careful ones stop to watch for a moment.

`ph_bot_human 0` gives stock behaviour. `2` or `3` gives the layer to one team only, to compare them side by side. It makes the bots neither stronger nor weaker: use `ph_bot_difficulty` for that.

Not changed: how their aim travels to a target, which is still the way Counter-Strike: Source bots turn and track. They don't learn from earlier matches either.

**Difficulty and even teams.** Each difficulty has its own 64 bots (`configs/perihelion_bots.db`) who differ only a little in skill. Changing `ph_bot_difficulty` replaces the bots that are playing. After every match the plugin compares kills and deaths and trades a few bots between the teams, so one side doesn't win all evening. People are counted but never moved.

## Spawn and zone editor

Give yourself admin rights with the *config* flag, join a team and type `ph_edit` in the console. Stand where the point should be, look the way players should face, and pick an entry: add a core, ring or team start point, place or resize a Domination zone or a Hardpoint, remove the nearest point, or save.
Saving writes `addons/sourcemod/configs/perihelion/<map>.cfg`. For this map `mapsrc/generate.py` writes that file too, so move lasting changes into the generator.

## Settings

`cfg/perihelion.cfg` runs once when the server starts. Changes made later, by an admin or a vote, stay until the server stops.

| Cvar | Default | Meaning |
|---|---|---|
| `ph_respawn` | 3.0 | Seconds from death to respawn, for humans and bots. |
| `ph_protect` | 1.5 | Seconds of spawn protection. Firing ends it early. |
| `ph_mode` | tdm | Mode for the next match: tdm, dom or hp. |
| `ph_layout` | auto | Map layout for the next match: auto, small or large. |
| `ph_layout_players` | 20 | auto: use the large layout above this many players. |
| `ph_time` | 600 | Match length in seconds. |
| `ph_intermission` | 16 | Seconds between matches, with the vote and the monorail finale. |
| `ph_bots` | 0 | Bots to keep on the server, 0 to 50. |
| `ph_bot_difficulty` | 2 | 0 easy, 1 normal, 2 hard, 3 expert. |
| `ph_bot_even` | 1 | 1: trade bots between the teams after each match so both are about equally strong. |
| `ph_bot_fill` | 0 | 1: ph_bots counts everyone, so bots leave as humans join. |
| `ph_bot_objective` | 0.7 | Share of bots that go for the zones in objective modes. |
| `ph_bot_idle` | 4.0 | Seconds a bot may stand still out of combat before it is sent somewhere. |
| `ph_bot_human` | 1 | Human-like bots: 0 stock behaviour, 1 all bots, 2 Lodge team only, 3 Diner team only (to compare). |
| `ph_killcam` | 1 | Show killcams to human players. |
| `ph_killcam_lead` | 2.5 | Seconds of play before the kill that a killcam shows. |
| `ph_killcam_tail` | 0.8 | Most seconds a killcam holds the final view after the kill. A respawn always ends it. |
| `ph_killcam_ghosts` | 28 | Most ghost players that may exist at once, over all killcams. |
| `ph_killcam_ghosts_per_view` | 7 | Most ghost players in one killcam. |
| `ph_killcam_gun_size` | 2.5 | The first-person weapon in a killcam is this much larger and further away. It looks the same, but the near edge of the view no longer cuts into it. |
| `ph_killcam_gun_x` | -13.0 | Forward offset of the first-person weapon in a killcam. |
| `ph_killcam_gun_z` | -1.0 | Vertical offset of the first-person weapon in a killcam. |
| `ph_dom_limit` | 200 | Points to win Domination. |
| `ph_dom_capture` | 10.0 | Seconds for one player to capture a neutral zone. |
| `ph_dom_neutralise` | 6.0 | Seconds for one player to neutralise an enemy zone. |
| `ph_dom_rate` | 5.0 | Seconds between points for each owned zone. |
| `ph_dom_boost` | 0.5 | Extra capture speed for each additional teammate. |
| `ph_dom_boost_max` | 2.0 | Highest capture speed multiplier. |
| `ph_hp_limit` | 250 | Points to win Hardpoint. |
| `ph_hp_rotate` | 60.0 | Seconds each hardpoint stays active. |
| `ph_tdm_limit` | 75 | Kills to win Team Deathmatch in the small layout. |
| `ph_tdm_limit_large` | 250 | Kills to win Team Deathmatch in the large layout. |
| `ph_spawn_traces` | 160 | Line of sight traces the spawn picker may use per tick. |
| `ph_stats` | 0 | Write spawn, death and position telemetry to logs/ph_stats_<port>.csv. |
| `ph_zone_large` | 1.35 | Zone radius multiplier in the large layout. |

## Known limitations

* **Stuck bots are moved.** A bot that gets nowhere for 9 seconds is put at another spawn point. In a 50-bot match that happens about once every one to two minutes over the whole server, most often behind the diner's kitchen.
* **The outer lanes are 4 seconds apart**, not 2: the plaza lies between them. Everything else is within 2 seconds of the next lane.
* **A few thin sightlines are longer than 1,500 units**, the longest about 2,100.
* **The server pauses for a moment when a 50-bot match changes**, because all players are placed in one step: 50 to 75 milliseconds on the test machine.
* **With about 50 players alive, some radar updates are dropped** and the server log fills with `UpdateRadar of 256 bytes`. The game's own message is one byte too long for the engine. It happens without this mod too.
* **In a killcam the gun is on the left.** The game mirrors its first-person guns itself, and a mirrored copy of the model is drawn inside out.
* **Bots aim like Counter-Strike: Source bots.** Only their movement and decisions are changed.
* **In the ordinary game, without the mod,** bots are the stock ones, and there is no killcam, mode choice or outer ring.
* **When the last person leaves, the bots blink.** The game engine throws out all bots at that moment. They are back in about a tenth of a second and the match goes on.
* **32-bit server only.** See *Installing on a server*.
* **On the same computer, join by the network address,** not `127.0.0.1`.

## How it is made

| Folder | Contents |
|---|---|
| `mapsrc/` | `generate.py` (layout, every size is a number near the top or in its function), `dress.py` (finish, signs, props, light), texture, sky and radar scripts, nav mesh |
| `materials/` | authored textures, written by the scripts |
| `scripting/` | the plugin, one file per part, and test plugins in `dev/` |
| `configs/` | settings, modes, spawns and zones, bot roster |
| `tools/` | compile, server, client, test and measuring scripts |
| `docs/TESTING.md` | every test with its measured result |

`mapsrc/dm_perihelion.vmf` opens in Hammer. It is written by `generate.py`, so the next build replaces changes made in it. `tools/env.sh` holds the paths to the game, the compile tools and Proton.

Run the commands on this page from this folder, `maps/dm_perihelion`. The scripts keep the compile tools (`sdk/`), the test server (`srv/`) and the test client (`client/`) next to the Git repository, outside it. Set `WORK` to build and run the server and client from another place; the measuring scripts in `tools/*.py` always look next to the repository.
