; KRABBEGANG - game/crabs.asm: crab records and what each state does.
;
; Record, 16 bytes:  0 state   1 x (bytes, 0-124)   2-3 line of the feet
;   4 direction (1 / -1)   5 counter   6 old x   7-8 old line   9-10 sprite
;   11 lines fallen   12 planks left   13 bit 0 climber, 1 glider, 2 will burst
;   14 steps until it bursts
; The feet line is the empty line just above the ground.
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    PUBLIC  crabs, crabs_clear, crabs_step, crab_hatch, crabs_place, n_stops, n_fuse, pop_all, count_dead, retire
    EXTERN  ground_at, ground_edit, ground_look, gd_block, steps, tile_flags
    EXTERN  snd_play
    EXTERN  redraw, trap_at, to_go, sprite_tab, fuse_digits
    EXTERN  n_out, n_home, n_dead, lv_door_x, lv_door_y, pn_ute, pn_hjemme

STEP_UP     equ 6               ; highest ledge a crab climbs
STEP_DOWN   equ 3               ; deepest dip it walks down
FALL_SPEED  equ 6               ; lines a step
FALL_MAX    equ 64              ; a longer fall kills
LAST_LINE   equ 500
DIG_EVERY   equ 4               ; steps for 2 lines
PLANK_EVERY equ 6               ; steps for a plank
SHRUG_STEPS equ 8
BORE_EVERY  equ 3               ; steps for 2 pixels
MINE_EVERY  equ 4               ; ... and 2 lines down
CLIMB_SPEED equ 2               ; lines a step
GLIDE_SPEED equ 3
END_STEPS   equ 6               ; splat and going home

    SECTION code_low
crabs_clear:
    ld      hl, crabs
    ld      de, crabs + 1
    ld      bc, NCRAB * 16 - 1
    ld      (hl), 0
    ldir
    ld      hl, crabs + 8       ; no old picture
    ld      de, 16
    ld      b, NCRAB
cl_loop:
    ld      (hl), $7F
    add     hl, de
    djnz    cl_loop
    ret

; crabs_place: all crabs out at once, for tests. HL = NCRAB x (x, line low,
; line high, direction).
crabs_place:
    push    hl
    call    crabs_clear
    pop     hl
    ld      a, NCRAB
    ld      (n_out), a
    ld      ix, crabs
    ld      b, NCRAB
cp_loop:
    ld      (ix + 0), ST_FALL
    ld      a, (hl)
    inc     hl
    ld      (ix + 1), a
    ld      a, (hl)
    inc     hl
    ld      (ix + 2), a
    ld      a, (hl)
    inc     hl
    ld      (ix + 3), a
    ld      a, (hl)
    inc     hl
    ld      (ix + 4), a
    ld      de, 16
    add     ix, de
    djnz    cp_loop
    ret

; crab_hatch: A = x, HL = line: a new crab in a free slot. Carry: none free.
crab_hatch:
    ld      c, a
    ld      ix, crabs
    ld      de, 16
    ld      b, NCRAB
hs_find:
    ld      a, (ix + 0)
    or      a
    jr      nz, hs_next
    ld      a, (ix + 8)         ; its last picture must be gone, too
    cp      $7F
    jr      z, hs_free
hs_next:
    add     ix, de
    djnz    hs_find
    scf
    ret
hs_free:
    ld      (ix + 0), ST_FALL
    ld      (ix + 1), c
    ld      (ix + 2), l
    ld      (ix + 3), h
    ld      (ix + 4), 1
    ld      (ix + 5), 0
    ld      (ix + 11), 0
    ld      (ix + 13), 0
    ld      (ix + 14), 0
    ld      hl, n_out
    inc     (hl)
    ld      a, 1
    ld      (pn_ute), a
    or      a
    ret

; crabs_step: move every crab one game step and choose its sprite.
crabs_step:
    ld      a, (n_stops)        ; (giving Stop makes it 1 until counted)
    or      a
    call    nz, find_stops
    xor     a
    ld      (n_fuse), a
    ld      ix, crabs
    ld      b, NCRAB
cs_loop:
    push    bc
    ld      a, (ix + 0)
    or      a
    jp      z, cs_next
    ld      c, a
    ld      a, (ix + 14)
    or      a
    ld      a, c
    call    nz, burn            ; returns A = the state
    ld      hl, cs_pose         ; the handlers return there
    push    hl
    add     a, a
    ld      hl, cs_jump - 2
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (hl)
    inc     hl
    ld      h, (hl)
    ld      l, a
    jp      (hl)
cs_pose:
    ld      a, (ix + 0)
    dec     a
    cp      ST_SPLAT - 1
    call    c, dangers
    pop     bc
    push    bc
    call    pose
cs_next:
    ld      de, 16
    add     ix, de
    pop     bc
    djnz    cs_loop
    ret
cs_jump:
    defw    walk, fall, stop, dig, build, shrug, climb, bore, mine
    defw    end_state, end_state, end_state, end_state

; dangers: water and traps where the crab's feet are.
dangers:
    ld      a, (ix + 2)         ; (as map_at, but every crab comes here)
    and     $F8
    ld      l, a
    ld      h, (ix + 3)
    add     hl, hl
    add     hl, hl
    ld      a, (ix + 1)
    add     a, 2
    rrca
    rrca
    and     $1F
    or      l
    ld      l, a
    ld      a, h
    add     a, MAP / 256
    ld      h, a
    ld      a, (hl)
    and     $7F
    ret     z                   ; sky
    ld      e, a
    ld      d, 0
    ld      hl, tile_flags
    add     hl, de
    ld      a, (hl)
    and     TF_WATER | TF_TRAP
    ret     z
    cp      TF_WATER
    jp      nz, trap_at
    call    snd_play
    defb    SFX_DROWN
    ld      (ix + 0), ST_DROWN
    ld      (ix + 5), 0
    ld      a, (ix + 2)         ; at the surface
    and     $F8
    inc     a
    ld      (ix + 2), a
    jp      count_dead

; pose: B = a number of its own -> the sprite for the crab's state.
pose:
    ld      a, (ix + 0)
    or      a
    ret     z
    ld      c, a
    ld      a, (ix + 4)
    rlca
    and     1
    ld      e, a                ; E = 1: facing left
    ld      a, c
    cp      ST_WALK
    jr      nz, ps_fall
    ld      a, (ix + 13)        ; the shell shows what it can always do
    and     3
    ld      hl, walk_frames
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (steps)          ; neighbours walk out of step
    add     a, b
    and     1
    sla     e
    add     a, e
    add     a, (hl)
    jr      ps_set
ps_fall:
    cp      ST_FALL
    jr      nz, ps_other
    ld      a, (ix + 11)
    cp      GLIDE_AFTER
    jr      c, ps_drop
    bit     SK_GLIDE, (ix + 13)
    ld      a, FR_GLIDE
    jr      nz, ps_side
ps_drop:
    bit     SK_CLIMB, (ix + 13)
    ld      a, FR_FALL_C
    jr      nz, ps_side
    ld      a, FR_FALL
ps_side:
    add     a, e
    jr      ps_set
ps_other:                       ; first frame, and how to choose from there
    add     a, a
    ld      hl, poses - 2 * ST_STOP
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      d, (hl)
    inc     hl
    ld      a, (hl)
    or      a
    jr      z, ps_count
    dec     a
    jr      z, ps_steps
    dec     a
    jr      z, ps_build
    dec     a
    jr      nz, ps_few
    ld      a, (steps)          ; 3: two for each side, by the clock
    rrca
    and     1
    jr      ps_two
ps_few:                         ; 4: the counter's bit 1. 5: always the same
    dec     a
    ld      a, 0
    jr      nz, ps_add
    ld      a, (ix + 5)
    rrca
    and     1
    jr      ps_add
ps_build:                       ; 2: ... by its own counter
    ld      a, (ix + 5)
    cp      PLANK_EVERY / 2
    ccf
    ld      a, 0
    adc     a, a
ps_two:
    add     a, e
    add     a, e
    jr      ps_add
ps_steps:                       ; 1: two frames, slowly
    ld      a, (steps)
    rrca
    rrca
    and     1
    jr      ps_add
ps_count:                       ; 0: by its own counter
    ld      a, (ix + 5)
    rrca
    and     3
ps_add:
    add     a, d
ps_set:                         ; A = frame
    call    sprite_of
    ld      (ix + 9), e
    ld      (ix + 10), d
    ld      a, (ix + 14)
    or      a
    ret     z
    ; it will burst: a picture of its own, with the seconds left on the shell
    ld      a, (ix + 0)
    cp      ST_SPLAT
    ret     nc
    push    de
    ld      a, b
    add     a, FR_OWN - 1
    call    sprite_of
    pop     hl
    ld      (ix + 9), e
    ld      (ix + 10), d
    push    de
    ld      bc, 4 * CRAB_H
    ldir
    ld      a, (ix + 14)
    add     a, 7
    rrca
    rrca
    rrca
    and     $1F
    cp      6
    jr      c, ps_digit
    ld      a, 5
ps_digit:
    ld      e, a                ; x 14
    add     a, a
    add     a, a
    add     a, a
    sub     e
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, fuse_digits - 14
    add     hl, de
    pop     de
    inc     e
    ld      b, 7
ps_line:
    ld      a, (hl)
    ld      (de), a
    inc     hl
    inc     e
    ld      a, (hl)
    ld      (de), a
    inc     hl
    inc     e
    inc     e
    inc     e
    djnz    ps_line
    ret
sprite_of:                      ; A = frame -> DE = its address
    ld      l, a
    ld      h, 0
    add     hl, hl
    ld      de, sprite_tab
    add     hl, de
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    ret
walk_frames:
    defb    0, FR_WALK_C, FR_WALK_G, FR_WALK_CG
poses:
    defb    FR_STOP, 1, FR_DIG, 4, FR_BUILD, 2, FR_SHRUG, 5
    defb    FR_CLIMB, 3, FR_BORE, 3, FR_MINE, 3
    defb    FR_SPLAT, 0, FR_HOME, 0, FR_BURST, 0, FR_DROWN, 0

; column: HL = mask byte and C = bit under the crab's middle at its feet line.
column:
    ld      a, (ix + 1)
    add     a, 2
    ld      e, a
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    jp      ground_at
; standing: Z if there is nothing under the crab's middle.
standing:
    call    column
    ld      de, 32
    add     hl, de
    ld      a, (hl)
    and     c
    ret
to_fall:
    ld      (ix + 0), ST_FALL
    ld      (ix + 11), 0
    ret
to_walk:                        ; walk on, or go in: it may have got to the door by
    ld      (ix + 0), ST_WALK   ; falling, climbing or working
    jp      wk_door

; --- walking ---------------------------------------------------------------------
walk:
    ld      a, (ix + 1)
    ld      (wk_x), a
    add     a, (ix + 4)
    cp      125
    jp      nc, wk_turn         ; edge of the level (also catches -1)
    ld      (ix + 1), a
    ld      a, (n_stops)
    or      a
    call    nz, meet_stop
    jr      c, wk_back
    call    column
    ld      a, (hl)
    and     c
    jr      z, wk_down
    ld      de, -32             ; in the ground: climb out, at most STEP_UP
    ld      b, 1
wk_up:
    add     hl, de
    ld      a, (hl)
    and     c
    jr      z, wk_rise
    inc     b
    ld      a, b
    cp      STEP_UP + 1
    jr      c, wk_up
    bit     SK_CLIMB, (ix + 13)
    jr      z, wk_back
    ld      a, (wk_x)           ; a climber: up along it
    ld      (ix + 1), a
    ld      (ix + 0), ST_CLIMB
    ret
wk_back:
    ld      a, (wk_x)           ; too high: stay and turn round
    ld      (ix + 1), a
wk_turn:
    ld      a, (ix + 4)
    neg
    ld      (ix + 4), a
    ret
wk_rise:
    ld      e, b
    ld      d, 0
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    or      a
    sbc     hl, de
    call    set_line
    jr      wk_door
wk_down:
    ld      de, 32
    ld      b, 0
wk_probe:
    add     hl, de
    ld      a, (hl)
    and     c
    jr      nz, wk_drop
    inc     b
    ld      a, b
    cp      STEP_DOWN + 1
    jr      c, wk_probe
    jp      to_fall
wk_drop:
    call    drop
wk_door:                        ; at the door of the hut?
    ld      a, (lv_door_x)
    cp      (ix + 1)
    ret     nz
    ld      hl, (lv_door_y)
    ld      a, l
    sub     (ix + 2)
    ld      l, a
    ld      a, h
    sbc     a, (ix + 3)
    ret     nz                  ; (stands above it)
    ld      a, l
    cp      4
    ret     nc
    call    snd_play
    defb    SFX_HOME
    ld      (ix + 0), ST_HOME
    ld      (ix + 5), 0
    ld      hl, n_home
    inc     (hl)
    ld      a, 1
    ld      (pn_hjemme), a
    ret
drop:                           ; B lines down
    ld      e, b
    ld      d, 0
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    add     hl, de
set_line:
    ld      (ix + 2), l
    ld      (ix + 3), h
    ret

; meet_stop: carry if the crab walks into a Stop crab.
meet_stop:
    ld      b, a
    ld      hl, stops
ms_loop:
    ld      a, (hl)             ; its x
    inc     hl
    sub     (ix + 1)
    bit     7, (ix + 4)
    jr      z, ms_right
    neg
ms_right:                       ; A = bytes ahead: touching at less than 4
    dec     a
    cp      CRAB_W - 1
    jr      nc, ms_next
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    dec     hl
    ld      a, (ix + 2)         ; within 8 lines?
    sub     e
    ld      e, a
    ld      a, (ix + 3)
    sbc     a, d
    ld      d, a
    ld      a, e
    add     a, 7
    ld      e, a
    ld      a, d
    adc     a, 0
    jr      nz, ms_next
    ld      a, e
    cp      15
    ret     c
ms_next:
    inc     hl
    inc     hl
    djnz    ms_loop
    or      a
    ret
find_stops:                     ; list the Stop crabs: x, line
    ld      ix, crabs
    ld      hl, stops
    ld      de, 16
    ld      bc, NCRAB * 256
fs_loop:
    ld      a, (ix + 0)
    cp      ST_STOP
    jr      nz, fs_next
    inc     c
    ld      a, (ix + 1)
    ld      (hl), a
    inc     hl
    ld      a, (ix + 2)
    ld      (hl), a
    inc     hl
    ld      a, (ix + 3)
    ld      (hl), a
    inc     hl
fs_next:
    add     ix, de
    djnz    fs_loop
    ld      a, c
    ld      (n_stops), a
    ret

; --- falling and the ends -----------------------------------------------------------
fall:
    ld      a, FALL_SPEED
    bit     SK_GLIDE, (ix + 13)
    jr      z, fl_speed
    ld      a, (ix + 11)
    cp      GLIDE_AFTER
    ld      a, FALL_SPEED
    jr      c, fl_speed
    ld      a, GLIDE_SPEED      ; under its sail
fl_speed:
    ld      (fl_lines), a
    call    column
    ld      de, 32
    ld      a, (fl_lines)
    ld      b, a
fl_probe:
    add     hl, de
    ld      a, (hl)
    and     c
    jr      nz, fl_land
    djnz    fl_probe
    ld      a, (fl_lines)
    ld      b, a
    call    fl_count
    ld      de, LAST_LINE       ; out of the level
    or      a
    sbc     hl, de
    ret     c
    call    snd_play
    defb    SFX_SPLAT
    call    count_dead
    jp      retire
fl_land:
    ld      a, (fl_lines)       ; empty lines before the ground
    sub     b
    ld      b, a
    call    fl_count
    bit     SK_GLIDE, (ix + 13)
    jp      nz, to_walk
    ld      a, (ix + 11)
    cp      FALL_MAX + 1
    jp      c, to_walk
    call    snd_play
    defb    SFX_SPLAT
    ld      (ix + 0), ST_SPLAT
    ld      (ix + 5), 0
count_dead:
    ld      hl, n_dead
    inc     (hl)
    ret
fl_count:                       ; B lines further; returns HL = line
    ld      a, (ix + 11)
    add     a, b
    jr      nc, fl_c1
    ld      a, 255
fl_c1:
    ld      (ix + 11), a
    jp      drop
; burn: IX has a countdown. A = its state, returned as it is afterwards.
burn:
    cp      ST_SPLAT
    ret     nc
    ld      hl, n_fuse
    inc     (hl)
    dec     (ix + 14)
    jr      z, bu_now
    push    af
    ld      a, (ix + 14)        ; a tick for each second
    and     7
    jr      nz, bu_wait
    call    snd_play
    defb    SFX_TICK
bu_wait:
    pop     af
    ret
bu_now:
    call    snd_play
    defb    SFX_BURST
    ld      (ix + 0), ST_BURST
    ld      (ix + 5), 0
    call    count_dead
    ld      a, TF_STEEL
    ld      (gd_block), a
    ld      hl, hole
bu_part:
    ld      a, (hl)             ; bytes to the side, first line, lines
    cp      $80
    jr      z, bu_drawn
    inc     hl
    ld      e, (hl)
    inc     hl
    ld      b, (hl)
    inc     hl
    add     a, (ix + 1)
    cp      125
    jr      nc, bu_part         ; beside the level
    push    hl
    push    af
    ld      a, e
    rlca
    sbc     a, a
    ld      d, a
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    add     hl, de
    pop     af
    ld      e, a
    ld      c, 0
    call    ground_edit
    pop     hl
    jr      bu_part
bu_drawn:
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, -12
    add     hl, de
    ld      a, (ix + 1)
    sub     2
    jr      nc, bu_left
    xor     a
bu_left:
    ld      c, a
    ld      a, (ix + 1)
    add     a, 6
    cp      129
    jr      c, bu_right
    ld      a, 128
bu_right:
    ld      b, a
    ld      a, 21
    call    redraw
    ld      a, ST_BURST
    ret
hole:                           ; 16 pixels wide, 21 lines, 8 of them under the feet
    defb    0, -12, 2, -1, -10, 3, 1, -10, 3, -2, -7, 11, 2, -7, 11
    defb    -1, 4, 3, 1, 4, 3, 0, 7, 2, $80

; pop_all: every crab gets a countdown, one step apart, and the hatch shuts.
pop_all:
    xor     a
    ld      (to_go), a
    ld      ix, crabs
    ld      de, 16
    ld      bc, NCRAB * 256 + FUSE
pa_crab:
    ld      a, (ix + 0)
    dec     a
    cp      ST_SPLAT - 1
    jr      nc, pa_next
    bit     SK_POP, (ix + 13)
    jr      nz, pa_next
    set     SK_POP, (ix + 13)
    ld      (ix + 14), c
    inc     c
    ld      hl, n_fuse          ; (as in gv_try)
    inc     (hl)
pa_next:
    add     ix, de
    djnz    pa_crab
    ret

end_state:
    inc     (ix + 5)
    ld      a, (ix + 5)
    cp      END_STEPS
    ret     c
retire:                         ; the slot is free again
    ld      (ix + 0), ST_NONE
    ld      hl, n_out
    dec     (hl)
    ld      a, 1
    ld      (pn_ute), a
    ret

; --- the skills -------------------------------------------------------------------
stop:
    call    standing
    jp      z, to_fall
    ret
dig:
    ld      a, TF_STEEL | TF_ONLY_L | TF_ONLY_R
    ld      (gd_block), a
    ld      e, (ix + 1)
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    inc     hl
    call    ground_look         ; anything left to dig?
    jp      z, to_fall
    and     2
    jp      nz, to_walk
    inc     (ix + 5)
    ld      a, (ix + 5)
    cp      DIG_EVERY
    ret     c
    ld      (ix + 5), 0
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, LAST_LINE
    or      a
    sbc     hl, de
    jp      nc, to_walk
    add     hl, de
    inc     hl
    inc     hl
    ld      e, (ix + 1)         ; (the second line may be steel already)
    push    hl
    call    ground_look
    pop     hl
    and     2
    jp      nz, to_walk
    dec     hl
    ld      e, (ix + 1)
    ld      bc, 2 * 256 + 0     ; 2 lines, clear
    call    ground_edit
    call    snd_play
    defb    SFX_DIG
    ld      b, 2
    jp      drop

build:
    call    standing
    jp      z, to_fall
    inc     (ix + 5)
    ld      a, (ix + 5)
    cp      PLANK_EVERY
    ret     c
    ld      (ix + 5), 0
    ld      a, (ix + 4)         ; the place after this plank
    add     a, a
    add     a, (ix + 1)
    cp      125
    jr      nc, bd_turn
    ld      (wk_x), a
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, 24              ; no room above the level's top
    or      a
    sbc     hl, de
    jr      c, bd_turn
    add     hl, de
    dec     hl
    dec     hl
    call    bd_solid            ; ground at the feet: walk on, up or back
    jp      nz, to_walk
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, -(CRAB_H + 1)
    add     hl, de
    call    bd_solid            ; ... at the head: back
    jr      nz, bd_turn
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    dec     hl
    ld      a, (ix + 1)         ; from the middle, 4 bytes ahead
    add     a, 2
    bit     7, (ix + 4)
    jr      z, bd_lay
    sub     3
bd_lay:
    ld      e, a
    ld      bc, 2 * 256 + 1     ; 2 lines, set
    call    ground_edit
    ld      a, (wk_x)
    ld      (ix + 1), a
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    dec     hl
    dec     hl
    call    set_line
    dec     (ix + 12)
    ld      a, (ix + 12)
    cp      3
    jr      c, bd_last
    call    snd_play
    defb    SFX_STEP
    ret
bd_last:                        ; the last three planks click
    call    snd_play
    defb    SFX_LAST
    or      a
    ret     nz
    ld      (ix + 0), ST_SHRUG
    ret
bd_turn:
    call    to_walk
    jp      wk_turn
bd_solid:                       ; HL = line: NZ if ground at the new middle
    ld      a, (wk_x)
    add     a, 2
    ld      e, a
    call    ground_at
    ld      a, (hl)
    and     c
    ret
shrug:
    call    standing
    jp      z, to_fall
    inc     (ix + 5)
    ld      a, (ix + 5)
    cp      SHRUG_STEPS
    jp      nc, to_walk
    ret

; climb: up along the wall in front.
climb:
    ld      b, CLIMB_SPEED
cm_line:
    push    bc
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, -CRAB_H
    add     hl, de
    jr      nc, cm_off          ; the top of the level
    ld      a, (ix + 1)         ; something over its head?
    add     a, 2
    ld      e, a
    call    ground_at
    ld      a, (hl)
    and     c
    jr      nz, cm_off
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    dec     hl
    call    set_line
    ld      a, (ix + 1)         ; is there still a wall?
    add     a, (ix + 4)
    ld      (wk_x), a
    add     a, 2
    ld      e, a
    call    ground_at
    ld      a, (hl)
    and     c
    pop     bc
    jr      z, cm_top
    djnz    cm_line
    ret
cm_top:
    ld      a, (wk_x)
    ld      (ix + 1), a
    jp      to_walk
cm_off:
    pop     bc
    call    wk_turn
    jp      to_fall

; ahead: for Bore and Hakke, every A steps: E = the next x, gd_block set.
; Carry: not now, or not possible (then it walks on or falls).
ahead:
    ld      (ah_every), a
    call    standing
    jr      nz, ah_stands
    call    to_fall
    scf
    ret
ah_stands:
    inc     (ix + 5)
    ld      a, (ah_every)
    ld      e, a
    ld      a, (ix + 5)
    cp      e
    ret     c
    ld      (ix + 5), 0
    ld      a, TF_STEEL | TF_ONLY_L
    bit     7, (ix + 4)
    jr      z, ah_right
    ld      a, TF_STEEL | TF_ONLY_R
ah_right:
    ld      (gd_block), a
    ld      a, (ix + 1)
    add     a, (ix + 4)
    ld      e, a
    ld      (wk_x), a
    cp      125
    ccf
    ret     nc
    call    to_walk             ; the level's edge
    scf
    ret
; look_at: E = x, A = lines from the feet: ground_look there.
look_at:
    push    de
    ld      e, a
    rlca
    sbc     a, a
    ld      d, a
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    add     hl, de
    pop     de
    push    de
    call    ground_look
    pop     de
    ret

bore:
    ld      a, BORE_EVERY
    call    ahead
    ret     c
    ld      hl, bore_lines      ; steel in the way?
    call    any_block
    jp      nz, to_walk
    ld      b, 2                ; ground at most 8 pixels ahead? (2, 4 bytes on)
    ld      e, (ix + 1)
bo_ahead:
    ld      a, (ix + 4)
    add     a, a
    add     a, e
    cp      125
    jr      nc, bo_none         ; past the level's edge
    ld      e, a
    push    bc
    ld      hl, bore_lines
bo_look:
    ld      a, (hl)
    or      a
    jr      z, bo_next
    inc     hl
    push    hl
    call    look_at
    pop     hl
    jr      z, bo_look
    pop     bc
    jr      bo_dig
bo_next:
    pop     bc
    djnz    bo_ahead
bo_none:
    jp      to_walk
bo_dig:
    call    snd_play
    defb    SFX_BORE
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, -(CRAB_H - 1)
    add     hl, de
    ld      a, (wk_x)
    ld      (ix + 1), a
    ld      e, a
    ld      bc, CRAB_H * 256
    jp      ground_edit
bore_lines:                     ; near enough each other to meet every cell
    defb    -9, -5, -1, 0
mine_lines:
    defb    -9, -4, 2, 0
any_block:                      ; NZ: ground that cannot be dug, at x = E
    ld      a, (hl)
    or      a
    ret     z
    inc     hl
    push    hl
    call    look_at
    pop     hl
    and     2
    jr      z, any_block
    ret

mine:
    ld      a, MINE_EVERY
    call    ahead
    ret     c
    ld      hl, mine_lines
    call    any_block
    jp      nz, to_walk
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, LAST_LINE - 1
    or      a
    sbc     hl, de
    jp      nc, to_walk
    add     hl, de
    call    snd_play
    defb    SFX_MINE
    inc     hl
    inc     hl
    call    set_line
    ld      de, -(CRAB_H + 1)
    add     hl, de
    ld      a, (wk_x)
    ld      (ix + 1), a
    ld      e, a
    ld      bc, (CRAB_H + 2) * 256
    jp      ground_edit

    SECTION bss_crabs
crabs:      defs NCRAB * 16
    SECTION bss
wk_x:       defs 1
fl_lines:   defs 1
ah_every:   defs 1
n_stops:    defs 1
n_fuse:     defs 1              ; crabs with a countdown
stops:      defs NCRAB * 3
