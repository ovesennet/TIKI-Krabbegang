# Checklist for a real TIKI-100

The game has been run on a real TIKI-100, but the automatic tests use MAME, which does not
model the TIKI's wait states. This list is for trying the game on a real machine, the most
important things first.

Write the disk that fits the drive (200, 400 or 800 KB; all have 10 sectors of 512 bytes a
track, MFM) to a disk without write protection. Note the machine's revision, its ROM
version and the drive.

## 1. Does it start?

- [ ] The game starts by itself, and the title picture is whole, with the right colours.
- [ ] The menu comes after space, and its crabs march.
- [ ] `AVSLUTT` leaves to the CP/M prompt, and `kat` works there.

## 2. Is it fast enough?

`T` during a level shows how many milliseconds a step takes, at the top of the panel. A
step has 128 ms; above that, the game runs slower than it should.

| Scene | In MAME | Real TIKI |
| --- | --- | --- |
| Level 1, all 10 crabs out, none digging | 32 ms | |
| Level 40, `+` to rate 99, about 20 crabs out | 64 ms | |
| The same, scrolling with arrow down | 103 ms | |

- [ ] A minute in the game takes about a minute (61 seconds in MAME). If it takes
  half of one or two, the game has misjudged the system's interrupt rate.

If it is too slow, the number of crabs out at once is `NCRAB` in `src\tiki.inc`.

## 3. Picture and scrolling

- [ ] The view scrolls evenly, and the panel is in its place afterwards.
- [ ] No stripes or snow while it scrolls with sounds playing.
- [ ] Crabs and cursor do not flicker.
- [ ] The five places have the right colours: levels 1, 2, 3, 5 and 18.

## 4. Keyboard

- [ ] All the keys on the help page (`H`) work, and `HJELP`.
- [ ] Two arrows at once move the cursor diagonally.
- [ ] `F` held together with an arrow, and with space.
- [ ] A key that is held counts as one press (try `P`).

## 5. Sound

- [ ] The music begins when the title picture is done, plays evenly in the menus and stops
  before a level.
- [ ] `L` turns sound and music off, and on again.
- [ ] No tone hangs while a level is read from the disk.
- [ ] The volume is right.

## 6. Disk

- [ ] Win level 1, turn the machine off and on: level 2 is open.
- [ ] Take the disk out and choose a new level: `DISKFEIL`. Put it back and press space.
- [ ] Win with a write protected disk: `RESULTATET BLE IKKE LAGRET`, and the game goes on.
