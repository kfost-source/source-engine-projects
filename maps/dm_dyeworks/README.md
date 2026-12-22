# dm_dyeworks

An original small, fast Counter-Strike: Source map: a walled cloth-dyeing yard. Team elimination, no bomb or hostages,
16 spawns a side, buy zones in both spawns, bot navigation included.

![Overview](build/shots/final_over_sw.jpg)

## Layout

    north
    +--------+-----------------------------------------+--------+
    | yard   |  BOILING HOUSE      |   RED COURT       |   yard |
    |--------|  two floors   ==bridge==  vats, cloth   |--------|
    | T hall :               COLOUR TOWER              : CT hall|
    |--------|  BLUE COURT  ==bridge==  DRYING LOFT    |--------|
    | yard   |  vats, cloth        |     two floors    |   yard |
    +--------+-----------------------------------------+--------+

- The plan is rotated 180 degrees about the tower, so both teams get the same routes and distances.
- Upstairs is one connected route: Boiling House, bridge, tower room, bridge, Drying Loft. It is reached by a stair inside
  each house and one from each court. Each house also has a hoist hole you can drop through.
- Each spawn hall is roofed, with three exits. A porch and baffle block every line of sight from the field to a spawn point.
- Hanging cloth hides you but does not stop bullets. The dye in the vats is waist deep.

## Play

Copy `build/dm_dyeworks.bsp` and `build/dm_dyeworks.nav` into `cstrike/maps/`, then in the console:

    map dm_dyeworks
    bot_quota 10

The .bsp contains all custom textures, the radar and the map description.

## Rebuild

Run these from this folder, `maps/dm_dyeworks`.

    python3 dm_dyeworks.py --check   # generate the .vmf, check spawns and sightlines, draw build/layout.png
    ./compile.sh fast | final        # compile with Valve's tools through Proton (THREADS=n, default 4)
    tools/client.sh start +map dm_dyeworks     # private windowed test client, port 27065; `stop` when done
    python3 tools/finish.py          # bakes reflections; then `tools/client.sh stop` and `start +map dm_dyeworks` again, and:
    python3 tools/nav.py             # bot mesh (always last: it is tied to the exact .bsp)

Checks: `tools/navcheck.py` (floors reachable), `tools/walk.py` (a player on every stair and door), `tools/bots.py` (bot match),
`tools/shots.py PREFIX` (screenshots).

| File | What it is |
| --- | --- |
| `dm_dyeworks.py` | all geometry, entities, checks and the radar |
| `textures.py` | paints every custom texture from scratch |
| `vmflib.py` | .vmf writer (from the earlier de_derrick project) |
| `.work/` | private compiler folder, Proton prefix and test client; safe to delete |

Everything else in the map is stock Counter-Strike: Source content.
