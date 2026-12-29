# Map converter for ReTricky and OpenTricky

Turns a map made in [Slopesmith](https://github.com/swax/OpenSlope) into a map you can race in ReTricky. The same converted map also works in OpenTricky. Everything you need to convert maps is described on this page.

A Slopesmith export (`.snowknife.zip`) has to be converted once. Putting the export itself into `mods\maps` does nothing.

## What you get in the game

- On **Select Venue**, a fourth prompt reads **custom maps** with the **R3** button (right stick pressed).
- **R3** opens the list of your custom maps. Use **up / down** to move, **select** to pick one, **previous** or **R3** to close the list.
- The picked map takes the place of the venue you are on: its title, description, author and preview picture are shown, and **select** races it in that venue's slot. Moving to another venue puts everything back.
- Custom maps can be raced in **Single Event** (race, showoff, time challenge) and **Practice**. They are not offered in **World Circuit** or the trick tutorial.
- Your best times and scores on custom maps are kept in their own file (see [Records](#records)). The records of the real venues are never changed.

## What you need

| You need | For | Where it goes |
|---|---|---|
| ReTricky or OpenTricky, with custom map support | playing custom maps | as usual |
| [Python 3](https://www.python.org/downloads/) (tick **Add python.exe to PATH** when installing) | converting | installed on your PC |
| your own SSX Tricky (USA) Xbox disc | converting | installed in ReTricky, or as a disc image |

The converter reads the course files (such as `data\models\gari.big`) from your own game. They are only ever read, and none of them are in this repository.

numpy and Pillow, the Python libraries the converter uses, are installed automatically the first time if they are missing.

## Converting a map

1. Put this folder (`Custom-Maps-Converter`) inside your ReTricky folder, next to `retricky.exe`.
2. In Slopesmith, export the map. You get its `.snowknife.zip`.
3. Drag the `.snowknife.zip` onto **`convert-map.cmd`** and wait about half a minute.
4. Start ReTricky. The map is in the **R3** list on Select Venue.

The converter finds the game in ReTricky's `game-data` and puts the map straight into ReTricky's `mods\maps`:

```
ReTricky\
    retricky.exe
    game-data\
    Custom-Maps-Converter\
    mods\
        maps\
            SLAW-TRACKED\
                custom.big          the course
                Slopesmith.json     title, author, description, version
                preview.png         the picture shown on the venue's screen (if the map has one)
```

Converting a map again replaces the older one of the same name.

### If the folder is somewhere else

The converter then uses the disc image OpenTricky is set up with (`settings.ini`). Without one, it asks once for your ReTricky folder or your disc image, and remembers the answer in `game-folder.txt`. Delete that file to be asked again.

With a disc image, the map goes into `output\mods\maps` in this folder. Copy the map's own folder from there into `mods\maps` of your game.

## What the converter fixes

**Props that can be knocked over.** Their shape and weight are stored on the course they come from, such as Merqury City. The converter reads them from that course on your disc. A prop that has none stays where it is when it is hit, because the game would crash otherwise.

**Maps that end at the finish line.** The results only come once the riders have come to rest, so they need ground behind the finish. If a map has none, the converter adds a snowy run-out of up to 160 m, with banks at its sides and end. It says so when it does. To have your own ground there instead, extend the map at least 60 m past the finish in Slopesmith, or use `--no-run-out` (below) to add nothing.

**Pictures of an odd size.** The Xbox can only draw textures whose sides are 4, 8, 16, 32 and so on. The converter resizes the others, such as 36 x 64.

## What is not converted yet

Fog volumes, a map's own sun glare and its own scrolling textures (`ParticleInstances.json`, `World.json` and `Scroll.json` in the export) are left out.

## Map details (Slopesmith.json)

The list and the venue screen show these fields from the map's `Slopesmith.json`:

| Field | Shown as |
|---|---|
| `title` | the map's name in the list and on the venue |
| `description` | the text under the venue |
| `author` | "Author: ..." after the description |
| `version` | "Version ..." after the author |
| `titleImage`, or the first of `screenshots`, or `preview` | the picture on the venue's screen |

Map makers set these in Slopesmith under **Scene > Map Details**. A map without a picture shows a "CUSTOM MAP / no preview" card instead.

## Records

Best times and scores on custom maps are saved in `custom_map_records.json`, in the same folder as your saves. There is one entry per map (its folder name). Each entry holds the course's three leaderboards (race, showoff and the third), five places each, with the name, rider and value. The `block` line is the same data as the game keeps it, and it is what the game reads back.

While you race a custom map, the results screen shows that map's own records. Before the game saves, and when you return to Select Venue, the venue's real records are put back, so your normal save never contains custom map times.

## For developers

- In OpenTricky, the game side is in [OpenTricky](https://github.com/SlawSimulation/OpenTricky/tree/custom-map-support): `port/src/custommaps.c`, together with `xboxrecomp/src/nv2a/nv2a_cmtex.c` and the list pictures in `xboxrecomp/src/nv2a/nv2a_btnicons.c`. The comments in those files explain each hook.
- The converter is `converter/make_package.py`. It reads the map's export and builds the Xbox `custom.big` (stem `custom`) with `lib/nc_package.py`: the course file (`nc_course.py`, with `nc_patches`, `nc_models`, `nc_instances`, `nc_materials`, `nc_texslots`, `nc_splines`, `nc_hash`), the world grid (`nc_ltg.py`), the course logic (`nc_ssfgen.py`, `nc_effects.py`), the AI and Show Off paths (`nc_paths.py`), the sounds (`nc_adl.py`) and the texture banks (`nc_textures.py`). The map is placed on Garibaldi as Snowknife does it: Garibaldi's own objects stay in the files (hidden) so every index still holds, and the map's are added after them.
- You can also run the converter by hand:

  ```
  python converter/make_package.py --auto <out maps folder> --xbox <ReTricky's folder, disc image, or folder with gari.big> <map>.snowknife.zip
  ```

  With ReTricky's folder, the map goes into its `mods/maps`. Add `--no-run-out` to leave the finish as it is.

- The bodies of props are read by `lib/prop_bodies.py`, and the ground behind the finish is made by `lib/run_out.py`. `python -m unittest discover tests` checks both without any game files.

- A Snowknife "Mod Manager" export (`.snowknife`) also still converts, through `converter/build_course.py`, if one is dropped instead.
- The course building is a port of [Snowknife](https://github.com/swax/OpenSlope) and [SSX-Library](https://github.com/swax/SSX-Library) (both GPL-3.0); the comments in `lib/nc_*.py` name the parts each one follows.

## Licence

The map converter is under the GNU General Public License, version 3 ([LICENSE](LICENSE)), like the Snowknife and SSX-Library code that it is a port of.
