; KRABBEGANG - game/level.asm: the level's numbers, hatch, clock and end.
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    EXTERN  snd_play
    PUBLIC  read_records, levels_count, level_head, level_body, level_no, n_levels, map_of, tile_flags, lv_tiles
    EXTERN  file_open, file_read, file_size
    PUBLIC  trap_step, trap_at, redraw, draw_changes
    EXTERN  song_in
    PUBLIC  level_init, hatch_step, clock_step, level_over, percent
    PUBLIC  lv_hatch_y, lv_name, lv_crabs, lv_save, lv_time, lv_rate, lv_door_x, lv_door_y, lv_skills
    PUBLIC  to_go, n_out, n_home, n_dead, seconds, rate, skills, hatch_wait
    EXTERN  crab_hatch, crabs_clear, ground_init, n_stops, n_fuse, count_dead, retire
    EXTERN  scroll, draw_box, poll

HATCH_OPENS equ 8               ; steps before the first crab
TRAP_SHUT   equ 12              ; steps a trap stays shut after catching a crab
MAX_TRAPS   equ 7
MAX_CHANGES equ 24

    SECTION code_low
; levels_count: A = n_levels = how many there are in LEVELS.DAT. Carry: no file.
levels_count:
    ld      hl, name_levels
    call    file_open
    ret     c
    call    file_size
    ret     c
    ld      de, LEVEL_RECS
    ld      a, -1
    or      a
lc_div:
    inc     a
    sbc     hl, de
    jr      nc, lc_div
    cp      MAX_LEVELS + 1
    jr      c, lc_set
    ld      a, MAX_LEVELS
lc_set:
    ld      (n_levels), a
    cp      1                   ; an empty file is an error, too
    ret

; level_head: read the numbers of level level_no. Carry: a disk error.
level_head:
    call    level_open
    ret     c
    ld      de, level_data
    jp      file_read
level_open:                     ; HL = the level's first record
    ld      hl, name_levels
    call    file_open
    ret     c
    ld      a, (level_no)
    ld      hl, 0
    ld      de, LEVEL_RECS
    or      a
lo_loop:
    ret     z
    add     hl, de
    dec     a
    jr      lo_loop             ; (ADD HL leaves Z from DEC, and carry is clear)

; level_body: read its map, and its tile set if another one is in memory.
level_body:
    ld      a, (level_no)
    inc     a
    ld      hl, map_of
    cp      (hl)
    jr      z, lb_tiles         ; it is there from last time
    ld      (hl), 0
    call    level_open
    ret     c
    inc     hl
    ld      de, MAP
    ld      b, 16
    call    read_records
    ret     c
    ld      a, (level_no)
    inc     a
    ld      (map_of), a
lb_tiles:
    ld      a, (lv_tiles)
    ld      hl, tiles_of
    cp      (hl)
    ret     z                   ; (carry is clear)
    ld      (hl), 0
    add     a, '0'
    ld      (name_tiles + 5), a
    ld      hl, name_tiles
    call    file_open
    ret     c
    ld      hl, 0
    ld      de, TILES
    ld      b, 32
    call    read_records
    ret     c
    ld      de, tile_flags
    ld      b, 1
    call    read_records
    ret     c
    ld      a, (lv_tiles)
    ld      (tiles_of), a
    ret
read_records:                   ; B records from HL to DE; both go on
    push    bc
    push    hl
    push    de
    call    file_read
    pop     de
    pop     hl
    pop     bc
    ret     c
    inc     hl
    ld      a, e                ; DE += 128
    add     a, 128
    ld      e, a
    jr      nc, rr_next
    inc     d
rr_next:
    djnz    read_records
    or      a
    ret
name_levels:
    defm    "LEVELS  DAT"
name_tiles:
    defm    "TILES1  DAT"

level_init:                     ; start the level that has been read
    ld      hl, MAP             ; whole again, if it has been played already
    ld      b, 2048 / 256
li_whole:
    res     7, (hl)
    inc     l
    jr      nz, li_whole
    inc     h
    djnz    li_whole
    ld      a, (lv_traps)       ; all traps open
    or      a
    jr      z, li_wait
    ld      b, a
    ld      hl, lv_traps + 1
li_open:
    push    bc
    push    hl
    ld      de, 2
    call    trap_tiles
    pop     hl
    ld      de, 10
    add     hl, de
    pop     bc
    djnz    li_open
li_wait:
    ld      hl, trap_wait
    ld      b, MAX_TRAPS
li_trap:
    ld      (hl), 0
    inc     hl
    djnz    li_trap
    xor     a
    ld      (n_changes), a
    ld      (n_fuse), a
    ld      (song_in), a        ; the ground goes where the tune was
    call    ground_init
    call    crabs_clear
    xor     a
    ld      (n_out), a
    ld      (n_home), a
    ld      (n_dead), a
    ld      (n_stops), a
    ld      a, HATCH_OPENS
    ld      (hatch_wait), a
    ld      a, 8
    ld      (clock_sub), a
    ld      a, (lv_crabs)
    ld      (to_go), a
    ld      a, (lv_rate)
    ld      (rate), a
    ld      hl, (lv_time)
    ld      (seconds), hl
    ld      hl, lv_skills
    ld      de, skills
    ld      bc, 8
    ldir
    ret

; hatch_step: a crab every 3 (rate 99) to 27 steps (rate 1).
hatch_step:
    ld      a, (to_go)
    or      a
    ret     z
    ld      hl, hatch_wait
    dec     (hl)
    ret     nz
    inc     (hl)                ; (if no slot is free: try again next step)
    ld      a, (lv_hatch_x)
    ld      hl, (lv_hatch_y)
    call    crab_hatch
    ret     c
    ld      hl, to_go
    dec     (hl)
    ld      a, 99
    ld      hl, rate
    sub     (hl)
    srl     a
    srl     a
    add     a, 3
    ld      (hatch_wait), a
    ret

; clock_step: a second is 8 steps (1.01 s). Carry: the second changed.
clock_step:
    ld      hl, clock_sub
    dec     (hl)
    ret     nz                  ; (DEC leaves carry clear from the caller's OR)
    ld      (hl), 8
    ld      hl, (seconds)
    ld      a, h
    or      l
    ret     z
    dec     hl
    ld      (seconds), hl
    ld      a, h                ; the last ten seconds are heard
    or      a
    jr      nz, cl_told
    ld      a, l
    cp      11
    jr      nc, cl_told
    call    snd_play
    defb    SFX_TIME
cl_told:
    scf
    ret

; level_over: Z when no crab can do anything more, or the time is up.
; When only Stop crabs are left they count as lost, unless a burst could still
; free one: there are two or more, and one burns or there is a Pop left.
level_over:
    ld      hl, (seconds)
    ld      a, h
    or      l
    ret     z
    ld      a, (to_go)
    or      a
    ret     nz
    ld      a, (n_out)
    or      a
    ret     z
    ld      hl, n_stops
    cp      (hl)
    ret     nz
    ld      a, (n_fuse)
    or      a
    ret     nz
    ld      a, (n_out)
    dec     a
    ret     z
    ld      a, (skills + SK_POP)
    or      a
    ret

; --- traps -------------------------------------------------------------------------
; A trap is 2 x 2 cells and catches the crab that reaches its middle. lv_traps:
; how many, then for each: cell x, y, its 4 tiles open, its 4 tiles shut.
trap_at:                        ; IX = a crab standing in a trap's cells
    ld      a, (lv_traps)
    or      a
    ret     z
    ld      b, a
    ld      hl, lv_traps + 1
    ld      de, trap_wait
ta_loop:
    ld      a, (hl)             ; its middle: x = cell * 4 + 2
    add     a, a
    add     a, a
    add     a, 2
    cp      (ix + 1)
    jr      nz, ta_next
    push    hl                  ; the same rows?
    inc     hl
    ld      a, (hl)
    inc     a
    add     a, a
    add     a, a
    add     a, a                ; (its low byte is enough: traps are not
    xor     (ix + 2)            ;  256 lines apart in the same column)
    and     $F8
    pop     hl
    jr      nz, ta_next
    ld      a, (de)
    or      a
    ret     nz                  ; it is shut: go on
    call    snd_play
    defb    SFX_TRAP
    ld      a, TRAP_SHUT
    ld      (de), a
    ld      de, 6
    call    trap_tiles
    call    count_dead
    jp      retire
ta_next:
    ld      a, l
    add     a, 10
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    inc     de
    djnz    ta_loop
    ret
trap_step:                      ; open those that have been shut long enough
    ld      a, (lv_traps)
    or      a
    ret     z
    ld      b, a
    ld      hl, lv_traps + 1
    ld      de, trap_wait
ts_loop:
    ld      a, (de)
    or      a
    jr      z, ts_next
    dec     a
    ld      (de), a
    jr      nz, ts_next
    push    bc
    push    de
    push    hl
    ld      de, 2
    call    trap_tiles
    pop     hl
    pop     de
    pop     bc
ts_next:
    ld      a, l
    add     a, 10
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    inc     de
    djnz    ts_loop
    ret
trap_tiles:                     ; HL = trap, DE = 2: its open tiles, 6: shut
    ld      c, (hl)             ; cell x
    inc     hl
    ld      b, (hl)             ; cell y
    dec     hl
    add     hl, de
    push    bc
    push    hl
    ld      l, b                ; map cell = MAP + y * 32 + x
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      b, 0
    add     hl, bc
    ld      bc, MAP
    add     hl, bc
    pop     de
    call    tt_cell
    inc     hl
    call    tt_cell
    ld      bc, 31
    add     hl, bc
    call    tt_cell
    inc     hl
    call    tt_cell
    pop     bc
    ld      l, b                ; its lines and bytes
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      a, c
    add     a, a
    add     a, a
    ld      c, a
    add     a, 8
    ld      b, a
    ld      a, 16
    jr      redraw
tt_cell:                        ; (DE) in the cell at HL, keeping its bit 7
    ld      a, (de)
    inc     de
    ld      c, a
    ld      a, (hl)
    and     $80
    or      c
    ld      (hl), a
    ret

; --- changes outside the crabs' own boxes ---------------------------------------------
; redraw: note that bytes C to B - 1, A lines (at most 22) from level line HL
; have changed. draw_changes draws them after the crabs.
redraw:
    push    af
    ld      a, (n_changes)
    cp      MAX_CHANGES
    jr      nc, rd_full
    inc     a
    ld      (n_changes), a
    dec     a
    push    hl
    ld      l, a                ; x 5
    ld      h, 0
    ld      e, a
    ld      d, h
    add     hl, hl
    add     hl, hl
    add     hl, de
    ld      de, changes
    add     hl, de
    pop     de
    ld      (hl), e
    inc     hl
    ld      (hl), d
    inc     hl
    ld      (hl), c
    inc     hl
    ld      (hl), b
    inc     hl
    pop     af
    ld      (hl), a
    ret
rd_full:
    pop     af
    ret
draw_changes:
    ld      a, (n_changes)
    or      a
    ret     z
    ld      b, a
    xor     a
    ld      (n_changes), a
    ld      hl, changes
dh_loop:
    push    bc
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    ld      c, (hl)
    inc     hl
    ld      b, (hl)
    inc     hl
    ld      a, (hl)
    inc     hl
    push    hl
    ld      l, a                ; DE = its first line in the view, HL = its end
    ld      h, 0
    push    hl
    ex      de, hl
    ld      de, (scroll)
    or      a
    sbc     hl, de
    ld      de, BIAS
    add     hl, de
    ex      de, hl
    pop     hl
    add     hl, de
    ld      a, h                ; ends above the view, or begins below it?
    or      a
    jr      nz, dh_end_far
    ld      a, l
    cp      BIAS + 1
    jr      c, dh_next
    cp      BIAS + VIEW_H + 1
    jr      c, dh_top
    ld      l, BIAS + VIEW_H
dh_top:
    ld      a, d
    or      a
    jr      nz, dh_clip         ; (negative)
    ld      a, e
    cp      BIAS
    jr      nc, dh_draw
dh_clip:
    ld      e, BIAS
dh_draw:
    ld      a, e
    cp      l
    jr      nc, dh_next
    ld      d, l
    call    draw_box
    call    poll
dh_next:
    pop     hl
    pop     bc
    djnz    dh_loop
    ret
dh_end_far:                     ; 256 and more, or negative
    rlca
    jr      c, dh_next
    ld      a, d
    or      a
    jr      nz, dh_next
    ld      l, BIAS + VIEW_H
    jr      dh_draw

; percent: A = crabs home in per cent of all, rounded down.
percent:
    ld      a, (n_home)
    ld      e, a
    ld      d, 0
    ld      hl, 0
    ld      b, 100
pc_mul:
    add     hl, de
    djnz    pc_mul
    ld      a, (lv_crabs)
    ld      e, a
    ld      a, -1
    or      a
pc_div:
    inc     a
    sbc     hl, de
    jr      nc, pc_div
    ret

    SECTION bss
level_no:   defs 1              ; 0 is the first
n_levels:   defs 1
map_of:     defs 1              ; the level whose map is in memory, + 1
tiles_of:   defs 1              ; ... and the tile set
tile_flags: defs 128
level_data: defs 128            ; tools\make-data.py
    defc    lv_name = level_data
    defc    lv_crabs = level_data + 24
    defc    lv_save = level_data + 25
    defc    lv_time = level_data + 26
    defc    lv_rate = level_data + 28
    defc    lv_hatch_x = level_data + 29
    defc    lv_hatch_y = level_data + 30
    defc    lv_door_x = level_data + 32
    defc    lv_door_y = level_data + 33
    defc    lv_tiles = level_data + 35
    defc    lv_skills = level_data + 40
    defc    lv_traps = level_data + 48
trap_wait:  defs MAX_TRAPS      ; steps until each opens
n_changes:  defs 1
changes:    defs MAX_CHANGES * 5 ; line (2), first byte, byte after, lines
to_go:      defs 1              ; crabs still in the hatch
n_out:      defs 1
n_home:     defs 1
n_dead:     defs 1
seconds:    defs 2
rate:       defs 1
skills:     defs 8              ; how many are left of each
hatch_wait: defs 1
clock_sub:  defs 1
