# Krabbegang

<p align="center"><img src="img/boks.png" width="420" alt="A mock-up of a game box for Krabbegang"></p>

A crowd-rescue puzzle game for the Norwegian **TIKI-100** computer (Z80 at 4 MHz, CP/M,
256x256 in 16 colours, AY-3-8912), written in Z80 assembly.

Hermit crabs drop out of a hatch and walk straight ahead until something stops them. They
see neither cliffs, water nor traps. You cannot steer them, but you can give them skills:
stop the others, build a bridge, dig, climb, or sail down under a jellyfish. Get enough of
them home to the hut before the time is up.

| | |
| --- | --- |
| ![Title](img/spill-tittel.png) | ![Building a bridge](img/spill-bro.png) |
| ![The jungle](img/spill-jungel.png) | ![Choosing a level](img/spill-brettvalg.png) |

- 40 levels in four groups, from one skill at a time to one of each
- Eight skills, up to 32 crabs out at once
- Five places: beach caves, jungle, basalt halls, crater and space station
- Vertical scrolling, sound effects, and music in the menus
- Progress and best results are saved on the disk
- All text in the game is in Norwegian

The name, art, levels, sounds and music are the game's own.

It is tested in MAME 0.287 and on a real TIKI-100. There is a
[checklist](docs/HARDWARE-TEST.md) for trying it on other machines.

## How to play

Choose a skill, put the cursor on a crab, and press space. Each level has only a few of each
skill, a time limit, and a percentage that must get home. The next level opens when you make
it. You can look around and give skills while the game is paused.

| Key | Action |
| --- | --- |
| Arrows | Move the cursor. The view follows |
| `TAB` | Jump to the next crab that can take the skill, and follow it |
| `1`-`8` | Choose a skill |
| Space (`MELLOMROM`) | Give the skill to the crab under the cursor |
| `+` `-` | Let the crabs out faster or slower |
| `P` | Pause. You can still look around and give skills |
| `F` | Fast forward while held |
| `L` | Sound and music off and on |
| `S` twice | Burst all the crabs, to end a level that cannot be won |
| `R` | Start the level again |
| `H` or `HJELP` | Show the keys |
| `BRYT` | Back to the menu |

In MAME, `BRYT` is Esc. `HJELP` has no key there unless the file in `tools\mame-ctrlr` is
used, which puts it on F8.

The skills:

| Key | Skill | What the crab does |
| --- | --- | --- |
| 1 | Klatre (climb) | Climbs vertical walls. Lasts the whole level |
| 2 | Sveve (glide) | Survives any fall. Lasts the whole level |
| 3 | Smelle (pop) | Counts down five seconds and blows a round hole. The crab is lost |
| 4 | Stoppe (stop) | Stands still and turns the others back |
| 5 | Bygge (build) | Lays twelve steps upwards. The last three click |
| 6 | Bore (tunnel) | Digs straight ahead |
| 7 | Hakke (mine) | Digs diagonally down |
| 8 | Grave (dig) | Digs straight down |

## Running it

`release.ps1` makes disks that start the game by themselves, and a player's guide in
Norwegian (`Spilleveiledning.pdf`):

| Disk | Format | MAME drive |
| --- | --- | --- |
| `Krabbegang-200.dsk` | 200 KB: one side, 40 tracks | `-fd1797:0 525ssdd` |
| `Krabbegang-400.dsk` | 400 KB: two sides, 40 tracks | `-fd1797:0 525dd` |
| `Krabbegang-800.dsk` | 800 KB: two sides, 80 tracks | `-fd1797:0 525qd` |

From the CP/M prompt, `krabbe` starts the game. The disk must not be write protected, or
the progress cannot be saved.

## Technical info

| | |
| --- | --- |
| Machine | TIKI-100: Z80 at 4 MHz, 64 KB RAM, 32 KB video RAM, AY-3-8912, CP/M |
| Program | `KRABBE.COM`, 23.4 KB, all in Z80 assembly. About 145 KB on the disk with its data |
| Screen | Mode 3, 256x256 in 16 colours. The view is 256x208, the panel 48 lines |
| Levels | 256x512 pixels, in 32x64 cells of 8x8. 128 tiles in a set |
| Ground | A mask of one bit per pixel, 16 KB: any pixel can be dug away or built on |
| Speed | A step is 128 ms, about 8 a second, with up to 32 crabs |

- **No flicker.** There is no room for a second screen. Crabs near each other share a box,
  which is put together in a buffer with the ground behind them and copied to video RAM
  once.
- **Scrolling** uses the hardware's vertical scroll latch, which is register 14 of the sound
  chip. It moves the whole picture, so the panel is put back in its place each time. The
  hardware cannot scroll sideways, and that is why the levels are tall.
- **Memory.** Video RAM covers the lower 32 KB while it is switched in. The drawing code, the
  sprites, the tiles and the map are therefore above `$8000`.
- **Sound** runs from the game's 62.5 Hz tick: effects on two channels, by priority, and
  a tune on all three in the menus.
- **Simulator.** `tools/sim.py` has the game's rules in Python and is tested against the
  real program, step for step. Every level has a solution, which the tests play.

More in [How Krabbegang works](docs/TECHNICAL.md): memory map, file formats, drawing, timing,
sound, and how to add tile sets. [The levels](docs/LEVELS.md) shows all 40 and how to make new
ones.

## Building

On Windows, with:

- PowerShell
- Python 3.12 with Pillow (`pip install pillow`)
- [z88dk](https://github.com/z88dk/z88dk) in `C:\z88dk`, or the folder of its programs in
  `$env:Z88DK_BIN`
- the TIKI-100's ROMs as MAME names them, in `roms\tiki100`: `tikirom-2.03w.u10` and
  `53ls140.u4`. They are not part of this repository. The build takes the font from the
  first one
- Microsoft Edge, only for the PDF guide in `release.ps1`

```powershell
.\build.ps1
```

makes `build\KRABBE.COM`, its data files and `dsk\work.dsk`, a 400 KB disk to play from. A
new build keeps the progress saved on that disk. The version at the bottom of the menu is the
date of the build, year first, and is set anew each time.

```powershell
.\release.ps1
```

builds the game and makes the three disks, the guide and `Krabbegang.zip` in `release\`.

To play in MAME, from this folder:

```powershell
C:\mame287\mame.exe tiki100 -rompath "$PWD\roms" -flop1 "$PWD\dsk\work.dsk" -slot1 "" -slot2 "" -ctrlrpath "$PWD\tools\mame-ctrlr" -ctrlr tiki
```

## Tests

The tests run the real program in MAME, without a window, and need a build. MAME is taken
from `C:\mame287\mame.exe`, or from `$env:MAME`. `$env:TIKI_JOBS` is how many run side by
side in a test program (8, but no more than half the processors). MAME's system interrupt has half
the rate of a real TIKI-100; with `$env:TIKI_TICK = 125` the tests run at the real one.

| Command | What it checks |
| --- | --- |
| `python tests\core\run.py` | Drawing: exact pictures, no flicker, even scrolling, time per step |
| `python tests\rules\run.py` | The rules of every skill, winning and losing, the keys |
| `python tests\files\run.py` | Menu, choice of level, saving, missing, damaged and full disks |
| `python tests\levels\run.py` | Every level is won with its solution |
| `python tests\levels\sim.py` | The simulator in `tools\sim.py` follows the program, step for step |
| `python tests\sound\run.py` | What is written to the AY, and what is heard |
| `python tests\music\run.py` | Every tick of the tune |
| `python tests\release\run.py` | The three release disks, each in its own kind of drive |

Each takes part of a test's name to run only some of them. The sound test needs NumPy.

## What is where

| Folder | Content |
| --- | --- |
| `src` | The game. `game`: rules, levels, input. `gfx`: drawing, panel, pages. `plat`: video, keyboard, files, sound, music. `text`: all texts |
| `tools` | Makes the graphics, levels, sounds, music and disks, all from Python source |
| `tests` | The tests above |
| `dsk` | System disks with the operating system and its `KAT.COM`, which the game's disks are made from |
| `docs` | [How the game works](docs/TECHNICAL.md), [the levels](docs/LEVELS.md), [hardware checklist](docs/HARDWARE-TEST.md) |
