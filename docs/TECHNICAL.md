# How Krabbegang works

- [Rules](#rules)
- [Screen](#screen)
- [Palette](#palette)
- [Tile sets](#tile-sets)
- [Terrain](#terrain)
- [Crabs and drawing](#crabs-and-drawing)
- [Timing](#timing)
- [Scrolling](#scrolling)
- [Memory](#memory)
- [Files on the disk](#files-on-the-disk)
- [Disk errors](#disk-errors)
- [Sound effects](#sound-effects)
- [Music](#music)
- [The pages between the levels](#the-pages-between-the-levels)
- [Texts](#texts)
- [Tools](#tools)

## Rules

- Crabs drop from the hatch at the release rate, 1-99: every 27th step at rate 1, every
  3rd at rate 99. The level sets the lowest rate. A step is 128 ms.
- A crab walks 2 pixels a step, turns at a wall, climbs a ledge of up to 6 pixels, and
  falls when the ground ends.
- A fall of more than 64 pixels kills it, unless it can glide. So do water, lava, the
  bottom of the level and traps.
- The level ends when every crab is home or dead, when the time is up, or when only Stop
  crabs are left and no burst can free one.
- **Climb** and **Glide** last the whole level, and a crab can have both. The shell shows
  it: yellow, blue, or both.
- **Pop** counts down 40 steps, then makes a hole 16 pixels wide and 21 lines high, 8 of
  them under the feet.
- **Stop** ends only with Pop, or when the ground under it goes away.
- **Build** lays 12 steps, each 2 pixels up.
- A working crab can be given another kind of work, which replaces the first.
- **Steel** cannot be dug or blown away. A skill given straight at it is used up.
- **Walls with arrows** can only be dug with Bore and Hakke, in the direction of the
  arrows. Pop goes through them.
- A **trap** takes the crab that reaches its middle, and is then shut for 12 steps while
  others pass.
- `S` twice within 4 seconds shuts the hatch and gives every crab a countdown, one step
  apart.
- When crabs overlap, the cursor prefers one that can take the chosen skill.

`tools/sim.py` has the same rules in Python, step for step.

## Screen

Mode 3, 256x256 pixels in 16 colours. The level view is lines 0-207; the panel is lines
208-255. A level is 256x512 pixels, about two and a half views high: the hardware can
scroll vertically, but not sideways.

Crabs are 8x10 pixels. The panel shows the chosen skill and what the crab under the cursor
does, crabs out, per cent home, release rate, time, the eight skills with their counts, and
a gauge of the whole level with the view (light) and the hut (yellow).

## Palette

One byte a colour, `RRRGGGBB`.

| # | Colour | Byte | # | Colour | Byte |
| --- | --- | --- | --- | --- | --- |
| 0 | Background (changes per tile set) | `$21` | 8 | Yellow | `$FC` |
| 1 | Dark grey | `$49` | 9 | Cream | `$FE` |
| 2 | Grey | `$92` | 10 | Purple | `$A2` |
| 3 | Sand | `$F5` | 11 | Driftwood brown | `$44` |
| 4 | Coral | `$E9` | 12 | Black | `$00` |
| 5 | Deep teal | `$12` | 13 | White | `$FF` |
| 6 | Light sea | `$5B` | 14 | Panel blue | `$06` |
| 7 | Orange (changes, may glow) | `$EC` | 15 | Accent (changes per tile set) | `$AD` |

Colour 7 goes through four steps, half a second each. That makes the lava and the
station's lamps glow for one palette write.

## Tile sets

![The five tile sets](../img/tilesets.png)

There are five: beach caves, jungle, basalt halls, crater and space station. Each has soft
and hard ground, a pool, a one-way wall, plants, hanging things, a trap, a hatch and a hut.
Steel looks the same everywhere.

To add one, give it an entry in each table of `tools/art_tiles.py`: `LOOKS` (colours),
`PLANTS`, `HANGS`, `TRAPS`, `SETS` (textures and materials) and, if it has a sky, `SKY`. It
becomes a file of its own, `TILES1.DAT` to `TILES9.DAT`; one set is in memory at a time.

A ground texture is 16x8 pixels, moved half its width in each row, like bricks. It looks
like 16x16 but takes half the tiles. A set has 128 tiles for all its levels.

How levels are made is described in [LEVELS.md](LEVELS.md).

## Terrain

A level is 32x64 cells of 8x8 pixels.

- **Map**: a byte per cell. Bits 0-6 are the tile; bit 7 means that the cell is changed.
- **Tiles**: 128 of 32 bytes, and a byte of flags for each: 1 solid, 2 steel, 4 may only
  be dug going left, 8 only going right, 16 water, 32 trap.
- **Mask**: a bit per pixel of the level, 16 KB, built from the tiles when a level starts.
  This is what crabs walk on and what digging clears.

An unchanged cell is copied from its tile. A changed one is drawn from the tile and the
mask together: where the mask is set but the tile is empty there is driftwood, so stairs
need no storage of their own.

## Crabs and drawing

A crab is a record of 16 bytes (described in `src/game/crabs.asm`) and has a state: walk,
fall, one for each skill, and several ends. At most 32 are out at once; the rest wait in
the hatch. They move 2 pixels at a time, so a sprite never has to be shifted.

Everything that changes in the view goes through `draw_box` in `src/gfx/compose.asm`:

1. Crabs near each other share a box, which covers their old and new places.
2. The ground of the box is drawn in a buffer (`STAGE`), then every crab that meets the
   box, then the cursor.
3. The buffer is copied to video RAM once.

Each pixel goes straight from its old to its new colour. There is no flicker, and crabs
that overlap cannot damage each other's picture.

A crab with a countdown has a sprite of its own, made each step, with the seconds on its
shell. Holes and traps are put in a list and drawn after the crabs.

## Timing

The game's tick is 62.5 Hz, 16 ms, and comes from the firmware's CTC interrupt. On a TIKI-100
that interrupt comes 125 times a second, and the ROM's own clock counts on it. In MAME 0.287
it comes 62.5 times, since the CTC there has 2 MHz and not 4. The game times it against the
CPU when it starts, and uses every second one if it is the fast kind (`src/plat/timer.asm`).

A step is 8 ticks: 128 ms, about 8 a second. All
rules count steps, so a late step makes the game slower but never changes what happens.
Fast forward plays two steps for each picture. `+` and `-` then change the rate four times as
fast, once they have been held for longer than a tap, since the game runs about that much faster.

Work per step with 32 crabs in view, in MAME:

| Scene | Work |
| --- | --- |
| All in one spot | 49 ms |
| Marching 12 pixels apart, as from a hatch | 82 ms |
| The same, all with a countdown | 99 ms |
| 6 of them digging | 122 ms |
| All apart and falling | 126 ms |
| 16 of them digging | 153 ms |

MAME does not model the wait states of a real TIKI-100, which will be slower. `T` during a
level shows the time per step instead of the crab's state.

## Scrolling

The cursor and the view have their own clock. `poll` in `src/game/input.asm` is called
between the boxes and while waiting for the next step. Every 2 ticks it moves the cursor 2
pixels, or 4 when the key has been held a while. Near the edge of the view, the view moves
instead:

1. The places of the crabs, and of the boxes still to be drawn, are moved.
2. The new lines, at most 4, are drawn with their crabs in a buffer (`STRIP`).
3. They are copied to where the latch will bring them into view: just under the view, or
   the last lines of the panel. So the view never shows a line that is not drawn.
4. The scroll latch gets its new value (register 14 of the AY).
5. The panel gets back the lines and the border it lost.

The latch moves the panel too. A plain panel can be put back fast enough not to be seen,
but not one with text, so the panel is plain while the view moves and is drawn again, item
by item, when it stops.

Addresses in video RAM are relative to the latch.

## Memory

| Address | Content | Size |
| --- | --- | --- |
| `$0100` | Rules, files, pages, texts | 15.75 KB |
| `$4000` | Ground mask during a level, music in the menus | 16 KB |
| `$8000` | Drawing, interrupt handler, sound and music players | 4 KB |
| `$9000` | Compose buffer and tables | 2 KB |
| `$9800` | Crab sprites, 6 in every 256 bytes | 4 KB |
| `$A800` | Level map | 2 KB |
| `$B000` | Tile set | 4 KB |
| `$C000` | Crabs and variables | 2 KB |
| `$C800` | Stack, from `$CBFE` down | 1 KB |

Video RAM covers `$0000-$7FFF` while it is switched in, so all that is used while drawing
is above `$8000`. `build.ps1` stops if a part outgrows its space. The low part is nearly
full.

## Files on the disk

| File | Content | Size |
| --- | --- | --- |
| `KRABBE.COM` | The game | 23.4 KB |
| `LEVELS.DAT` | 40 levels of 2,176 bytes | 85 KB |
| `TILES1.DAT`-`TILES5.DAT` | Tile sets of 4,224 bytes | 20.6 KB in all |
| `TITTEL.DAT` | The title picture, packed. The game also starts without it | 12 KB |
| `MUSIKK.DAT` | The tune. The game also starts without it | 2.1 KB |
| `KRABBE.SAV` | Progress, written by the game | 128 bytes |

They take about 145 KB, so the game does not fit the TIKI's 90 KB format.

A level is a header of 128 bytes and the map of 2,048:

| Byte | Content |
| --- | --- |
| 0-23 | Name, ends with 0 |
| 24, 25 | Crabs, per cent to save |
| 26-27, 28 | Seconds, lowest release rate |
| 29, 30-31 | The hatch: x in units of 2 pixels, line |
| 32, 33-34 | The door of the hut: x, line |
| 35 | Tile set, 1-9 |
| 40-47 | How many of each skill |
| 48 | Number of traps, at most 7 |
| 49- | For each trap: cell x, y, its 4 tiles open, its 4 tiles shut |

A tile set is 128 tiles of 32 bytes (4 bits a pixel, the low half is the left pixel) and
then the 128 flags.

`KRABBE.SAV` is `KG1`, 0, the number of levels open, 3 free bytes, the best result of each
level (per cent + 1, 0 = not won), and a check byte last. A missing or damaged file
means a new player. If the disk cannot be read, the game says so and tries again, and never
writes a new file over the old one.

The packing of the title picture is described in `tools/make-title.py`, the music file in
`tools/make-music.py`.

## Disk errors

CP/M prints `Bdos Err` and leaves the program when a disk is bad, swapped or write
protected. While the game runs, its four error vectors lead back to the game, which shows a
message instead (`src/plat/files.asm`). They are put back when the game ends. In a CP/M
where the vectors do not look as expected, they are left alone.

A win is not lost if it cannot be saved: the game says so and goes on, and writes the
result with the next one that can be saved.

## Sound effects

`tools/make-sound.py` has the 21 effects, each a priority and a list of steps: length, tone
and glide, noise, volume and fade.

- The game only notes which effect it wants, in a line that keeps all registers:
  `call snd_play`, `defb SFX_HOME`. The tick does all writing to the AY.
- Effects use channels A and B. A new one takes a silent channel, or the one with the least
  important sound.
- The AY's register 14 is the scroll latch. The sound never writes to it, keeps bit 6 of
  register 7 set, and the scrolling writes with interrupts off.
- Before the disk is used, a short sound may end and a long one is cut: the tick can stand
  still while the disk is read, and a tone would hang.

## Music

The tune is written as notes and instruments in `tools/make-music.py`, and lasts two minutes
before it repeats. `python tools\make-music.py --wav` also makes `build\music.wav`, about as
it sounds.

`src/plat/music.asm` plays it from the tick: chords on channel A, bass and drums together on
B, and the melody on C. An effect borrows A or B for as long as it lasts. The file is read
to `$4000`, where the ground mask is during a level, so it is read again after one. The
player keeps its variables there, too.

## The pages between the levels

![Menu, choice of level, before and after a level](../img/pages.png)

They share `src/gfx/page.asm`: stars, the beach at night with crabs on their way from the
cave to the hut, large headings, and up to 14 "actors", crabs that stand in one place and
do something. `page_idle` moves it all while a page waits for a key.

Before a level, crabs show the skills it has, and how many. After it, ten crabs stand for
10 % each.

## Texts

All texts are in `src/text/tekst.txt`, in UTF-8 and each with its largest length.
`make-text.py` converts them to the TIKI's font, where `[ \ ]` are Æ Ø Å and `{ | }` are
æ ø å. It stops on a letter the font lacks and on a text that is too long. A line has 32
characters.

## Tools

| File in `tools` | What it does |
| --- | --- |
| `levels.py` | The levels, and a solution to each |
| `draw.py` | Draws a level and cuts it into tiles |
| `art_tiles.py`, `art_sprites.py` | The tile sets; the crabs and the skill icons |
| `make-data.py` | Levels, tile sets, sprites, icons and font to `build\data` |
| `make-title.py` | The title picture, the logo and the beach, drawn and packed |
| `make-sound.py`, `make-music.py`, `make-text.py` | Effects, tune and texts |
| `make-guide.py` | The player's guide as a PDF |
| `sim.py`, `try.py` | The rules in Python, and playing the levels with them |
| `sheet.py` | Pictures of all sprites, tiles and levels in `build`, for looking at |
| `dsk-addfile.py` | Puts files into TIKI-100 disk images, and sets what starts at boot |
| `mame-drive.lua` | Runs MAME by a list of steps; used by the tests |

`tests/trace.py` plays a level of the tests with a list of skills and prints where each crab
is at the steps asked for.
