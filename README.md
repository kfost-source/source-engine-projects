# Source Engine Projects

Original multiplayer maps and server-side gameplay mods for Counter-Strike: Source, built from code. Python scripts generate the level geometry and paint the textures, SourcePawn adds the game rules, and automated tests measure the result in the running game.

| dm_perihelion | dm_dyeworks |
|---|---|
| ![Overview of dm_perihelion, a space-age roadside stop at golden hour](maps/dm_perihelion/docs/screenshots/overview.jpg) | ![Overview of dm_dyeworks, a walled cloth-dyeing yard](maps/dm_dyeworks/build/shots/final_over_sw.jpg) |
| Map and arcade mod, finished | Map, playable |

## What this project covers

| Area | In this repository |
|---|---|
| **Level design** | Two original layouts, planned around travel times, sightlines and protected spawn areas, then checked by measurement |
| **Procedural generation** | Python generators that write complete level files, custom textures, a sky and radar images |
| **Gameplay programming** | A modular SourcePawn plugin: three game modes, a killcam replay system, spawn selection, a loadout menu, an in-game editor and a bot behavior layer |
| **Test automation** | Scripts that drive a real game client and server to walk rooms, stage situations, run bot matches and record the results |
| **Tooling** | Readers and writers for the engine's file formats, and build scripts that run the Windows compile tools on Linux |

## Maps

### dm_perihelion

A close-quarters map with its own server-side arcade mod. A motor lodge and a diner overlook a sunken plaza with a stalled monorail car across the middle.

![The central plaza in Hardpoint mode](maps/dm_perihelion/docs/screenshots/hud_hp.jpg)

* Team Deathmatch, Domination and Hardpoint, with 3 second respawns and a killcam from the opponent's own view.
* Bots with different temperaments that strafe, peek, chase and fall back, on top of the game's own navigation and aiming.
* Measured with 50 bots and one real game client played by a script: 66.66 ticks per second, with 10 gaps over 22 ms in 6 minutes.
* 36 bot matches with 5,012 respawns: 0.0 % appeared in an enemy's view, and each side scored 50 % of the kills.

**Status: finished.** The files to install are under [Releases](https://github.com/kfost-source/source-engine-projects/releases). The [test record](maps/dm_perihelion/docs/TESTING.md) lists each result, including the few targets that were missed.

[Read more about dm_perihelion](maps/dm_perihelion/README.md)

### dm_dyeworks

A small, fast team elimination map set in a walled cloth-dyeing yard.

![The Red Court in dm_dyeworks](maps/dm_dyeworks/build/shots/final_red.jpg)

* The plan is rotated 180 degrees about a central tower, so both teams get the same routes and distances.
* A connected upper route runs through two houses, two bridges and the tower.
* The generator checks the 32 spawn points for space, sightlines into the spawn areas and the longest open view on every run.
* Navigation for bots is included.

**Status: playable.** The finished map files are in [`build/`](maps/dm_dyeworks/build/), ready to copy into the game.

[Read more about dm_dyeworks](maps/dm_dyeworks/README.md)

## How it is organized

```
maps/
  dm_perihelion/   map, arcade mod, tools and test record
  dm_dyeworks/     map, tools and finished map files
mods/              mods that are not tied to one map
```

Each folder stands on its own, with its own README, sources and build scripts. A new map goes in `maps/<map name>/` and a new mod in `mods/<mod name>/`.

## Building

The build scripts run on Linux and need Python 3 with Pillow, Counter-Strike: Source, its compile tools and Proton. Perihelion also needs a dedicated server with MetaMod:Source and SourceMod. The commands are in each map's README.

## Credits

Counter-Strike: Source, the Source engine and the game's stock content belong to Valve. This is an independent project and is not affiliated with or endorsed by Valve.

## License

Copyright (C) 2026 Kurt Foster

The original work in this repository, including the maps, textures, mods, scripts and documents, is licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). You may use, change and share it. If you share it or a version you changed, keep the copyright notice, use the same license and make the source available. It comes without any warranty.

The license does not cover anything that belongs to others, such as Counter-Strike: Source, the Source engine and the stock content the maps refer to. The Perihelion mod is built on [SourceMod](https://www.sourcemod.net/), which is licensed under GPL version 3 with an exception that allows use with the Source engine.
