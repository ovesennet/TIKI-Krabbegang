; KRABBEGANG - gfx/page.asm: what the pages between the levels share: black with
; stars, the beach at night with crabs on their way home, large headings, and
; "actors": crabs that stand in one place and do something.
    INCLUDE "tiki.inc"
    PUBLIC  page, page_clear, page_idle, add_actor, move_first, print_big, menu_logo, skill_crabs, skill_frames
    EXTERN  vram_on, vram_off, fill_lines, tick_count, sprite_tab, unpack, bg_paper, glyph_of, glyph_buf, title_up

BEACH_TOP   equ 188             ; (its picture: tools\make-title.py)
BAND        equ (BEACH_TOP + 29) * 128  ; the ten lines the crabs walk in
WAY         equ 104             ; steps from the cave to the hut
WAY_FROM    equ 10              ; byte column of the cave's opening
WALKERS     equ 8               ; ... 13 steps apart
ACTORS      equ 14              ; room for so many
SHADOW      equ $EE

    SECTION code_high
; crab_on: the sprite HL at video address DE, on black.
crab_on:
    di
    call    vram_on
    ld      b, NMASK / 256
    ld      a, CRAB_H
co_line:
    push    af
    REPT    CRAB_W
    ld      c, (hl)
    ld      a, (bc)
    and     PAPER
    or      c
    ld      (de), a
    inc     hl
    inc     de
    ENDR
    ld      a, e
    add     a, 128 - CRAB_W
    ld      e, a
    jr      nc, co_next
    inc     d
co_next:
    pop     af
    dec     a
    jr      nz, co_line
    jr      vram_done

; walk_on: the sprite HL on the beach, one byte right of video address DE. The
; beach behind it, and in the byte it left, comes from the copy in STAGE.
walk_on:
    push    ix
    ld      ix, STAGE - BAND
    add     ix, de
    di
    call    vram_on
    ld      a, CRAB_H
wo_line:
    push    af
    ld      b, NMASK / 256
    ld      a, (ix + 0)
    ld      (de), a
    REPT    CRAB_W
    inc     de
    inc     ix
    ld      c, (hl)
    ld      a, (bc)
    and     (ix + 0)
    or      c
    ld      (de), a
    inc     hl
    ENDR
    ld      bc, 128 - CRAB_W
    add     ix, bc
    ex      de, hl
    add     hl, bc
    ex      de, hl
    pop     af
    dec     a
    jr      nz, wo_line
    pop     ix
vram_done:
    call    vram_off
    ei
    ret

band_copy:                      ; the beach without crabs, to STAGE
    ld      hl, BAND
    ld      de, STAGE
    ld      bc, CRAB_H * 128
    di
    call    vram_on
    ldir
    jr      vram_done

star_at:                        ; colour byte C at video address DE
    di
    call    vram_on
    ld      a, c
    ld      (de), a
    jr      vram_done

; big_glyph: glyph_buf at video address DE, twice as large, with a shadow. Two
; pixels are a byte, so each bit is one. HL = the inks of its 16 lines.
big_glyph:
    di
    call    vram_on
    push    de
    push    hl
    ld      hl, 2 * 128 + 1
    add     hl, de
    ex      de, hl
    ld      hl, inks_shadow
    call    big_pass
    pop     hl
    pop     de
    call    big_pass
    jr      vram_done
big_pass:
    push    ix
    push    hl
    pop     ix
    ld      hl, glyph_buf
    ld      b, 16
bp_line:
    push    bc
    ld      c, (hl)
    push    hl
    push    de
    ld      h, (ix + 0)
    inc     ix
    ld      b, 8
bp_bit:
    rl      c
    jr      nc, bp_skip
    ld      a, h
    ld      (de), a
bp_skip:
    inc     de
    djnz    bp_bit
    pop     hl
    ld      de, 128
    add     hl, de
    ex      de, hl
    pop     hl
    pop     bc
    bit     0, b                ; every row twice
    jr      z, bp_same
    inc     hl
bp_same:
    djnz    bp_line
    pop     ix
    ret
inks_glad:
    defb    $DD, $99, $88, $88, $88, $88, $88, $33, $33, $33, $44, $44, $44, $44, $44, $44
inks_sad:
    defb    $DD, $99, $33, $33, $44, $44, $44, $44, $44, $44, $44, $44, $44, $44, $44, $44
inks_shadow:
    defs    16, SHADOW

    SECTION code_low
; page_clear: all black, and nothing that moves.
page_clear:
    xor     a
    ld      (n_actors), a
    ld      (n_stars), a
    dec     a
    ld      (idle_was), a       ; what moves is drawn at the first page_idle
    ld      a, PAPER
    ld      (bg_paper + 1), a
    xor     a
    ld      (title_up), a       ; (0: it is not, any more)
    ld      de, 256 * 128       ; 16 lines at a time, or the music would limp
pc_part:
    push    de
    ld      hl, PAPER * 257
    ld      b, 16
    call    fill_lines
    pop     de
    ld      a, d
    sub     16 / 2
    ld      d, a
    jr      nz, pc_part
    ret

; page: black with A stars, and the beach.
page:
    push    af
    call    page_clear
    ld      hl, beach
    ld      bc, beach_end - beach
    ld      de, BEACH_TOP * 128
    call    unpack_low
    pop     af
    ld      (n_stars), a
    ld      b, a
pa_star:
    push    bc
    ld      a, b
    dec     a
    ld      c, $CD
    call    star
    pop     bc
    djnz    pa_star
    ret
menu_logo:
    ld      hl, logo
    ld      bc, logo_end - logo
    ld      de, 12 * 128
unpack_low:                     ; the packed picture HL, BC bytes, at DE. It goes
                                ; through STAGE, so the beach is copied there again
    push    de
    ld      de, STAGE
    ldir
    pop     de
    ld      hl, STAGE
    call    unpack
    jp      band_copy
star:                           ; star A in colour byte C
    ld      l, a
    ld      h, 0
    add     hl, hl
    ld      de, stars
    add     hl, de
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    jp      star_at

; add_actor: A = frame at video address DE. It changes with the next frame, or
; + SLOW: at a quarter of the speed, + STILL: never. Keeps BC, DE and HL.
add_actor:
    push    hl
    push    bc
    ld      b, a
    ld      hl, n_actors
    ld      a, (hl)
    inc     (hl)
    ld      c, a
    add     a, a
    add     a, c
    ld      c, a
    ld      a, b
    ld      b, 0
    ld      hl, actors
    add     hl, bc
    ld      (hl), e
    inc     hl
    ld      (hl), d
    inc     hl
    ld      (hl), a
    pop     bc
    pop     hl
    ret
; move_first: the first actor goes to DE. Keeps BC.
move_first:
    push    bc
    push    de
    ld      de, (actors)
    ld      a, FR_EMPTY
    call    crab_at
    pop     de
    ld      (actors), de
    ld      a, (idle_was)
    and     1
    ld      hl, actors + 2
    add     a, (hl)
    call    crab_at
    pop     bc
    ret
crab_at:                        ; frame A at video address DE, on black
    call    frame_of
    jp      crab_on
frame_of:                       ; HL = the picture of frame A
    ld      l, a
    ld      h, 0
    add     hl, hl
    ld      bc, sprite_tab
    add     hl, bc
    ld      a, (hl)
    inc     hl
    ld      h, (hl)
    ld      l, a
    ret

; skill_crabs: the eight skills as crabs using them, a cell each, from video
; address DE on; HL = how much further the next one is.
skill_crabs:
    ld      bc, skill_frames
sc_next:
    ld      a, (bc)
    inc     bc
    cp      $FF
    ret     z
    call    add_actor
    ex      de, hl
    add     hl, de
    ex      de, hl
    jr      sc_next

; page_idle: called while a page waits: every 8th tick all that moves goes on.
page_idle:
    ld      a, (tick_count)
    rrca
    rrca
    rrca
    and     1
    ld      hl, idle_was
    cp      (hl)
    ret     z
    ld      (hl), a
    ld      hl, idle_n
    inc     (hl)
    ld      a, (n_actors)
    or      a
    jr      z, pi_beach
    ld      b, a
    ld      hl, actors
pi_actor:
    push    bc
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    ld      b, (hl)
    inc     hl
    push    hl
    ld      a, (idle_was)
    bit     6, b
    jr      z, pi_fast
    xor     a
pi_fast:
    bit     7, b
    jr      z, pi_frame
    ld      a, (idle_n)
    rrca
    rrca
    and     1
pi_frame:
    ld      c, a
    ld      a, b
    and     $3F
    add     a, c
    call    crab_at
    pop     hl
    pop     bc
    djnz    pi_actor
pi_beach:
    ld      a, (n_stars)        ; without stars there is no beach
    or      a
    ret     z
    ld      a, (star_was)       ; one star dims, the last one is back
    ld      hl, n_stars
    cp      (hl)
    ld      c, $CD
    call    c, star
    ld      a, (star_was)
    add     a, 7
    and     31
    ld      (star_was), a
    ld      hl, n_stars
    cp      (hl)
    ld      c, $C2
    call    c, star
    ld      hl, way_at
    ld      a, (hl)
    inc     a
    cp      WAY
    jr      c, pi_way
    xor     a
pi_way:
    ld      (hl), a
    ld      b, WALKERS
pi_walker:
    push    bc
    push    af
    ld      c, a                ; how far it is
    add     a, WAY_FROM - 1
    ld      e, a
    ld      d, 0
    ld      hl, BAND
    add     hl, de
    ex      de, hl
    ld      a, c
    cp      3                   ; out of the cave ...
    jr      nc, pi_out
    ld      a, FR_HOME + 2
    sub     c
    jr      pi_draw
pi_out:
    sub     WAY - 4             ; ... and in at the hut
    jr      c, pi_walk
    cp      3
    jr      z, pi_gone
    add     a, FR_HOME
    jr      pi_draw
pi_gone:
    ld      a, FR_EMPTY
    jr      pi_draw
pi_walk:
    ld      a, c
    and     1
    ld      c, a
    ld      a, b
    ld      hl, shells - 1
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (hl)
    add     a, c
pi_draw:
    call    frame_of
    call    walk_on
    pop     af
    pop     bc
    add     a, WAY / WALKERS
    cp      WAY
    jr      c, pi_next
    sub     WAY
pi_next:
    djnz    pi_walker
    ret

; print_big: HL = text, B = line, C = 0 glad or 16 sad colours; centred, 16
; characters at most.
print_big:
    push    hl
    ld      a, 64 + 4
pb_len:
    sub     4
    ld      e, (hl)
    inc     hl
    inc     e
    dec     e
    jr      nz, pb_len
    ld      d, b                ; DE = line * 128 + byte
    srl     d
    ld      e, 0
    rr      e
    or      e
    ld      e, a
    ld      b, 0
    ld      hl, inks_glad
    add     hl, bc
    ld      b, h
    ld      c, l
    pop     hl
pb_char:
    ld      a, (hl)
    or      a
    ret     z
    inc     hl
    push    hl
    push    de
    push    bc
    call    glyph_of
    pop     hl
    pop     de
    push    de
    push    hl
    call    big_glyph
    pop     bc
    pop     hl
    ld      de, 8
    add     hl, de
    ex      de, hl
    pop     hl
    jr      pb_char

    SECTION data_low
shells:
    defb    0, FR_WALK_G, 0, FR_WALK_C, 0, 0, FR_WALK_CG, 0
skill_frames:
    defb    FR_CLIMB, FR_GLIDE + SLOW, FR_BURST + SLOW, FR_STOP + SLOW, FR_BUILD, FR_BORE, FR_MINE, FR_DIG, $FF
; video addresses: line * 128 + byte column. All pages with the beach have the first
; STARS_FEW, over it and at the very top. The others are where only few pages have text.
stars:
    defw    190 * 128 + 30, 203 * 128 + 37, 195 * 128 + 49, 207 * 128 + 58, 191 * 128 + 66, 201 * 128 + 75
    defw    198 * 128 + 101, 190 * 128 + 122, 2 * 128 + 9, 4 * 128 + 31, 1 * 128 + 77, 3 * 128 + 98, 5 * 128 + 119, 193 * 128 + 2
    defw    66 * 128 + 4, 81 * 128 + 3, 93 * 128 + 21, 111 * 128 + 8, 122 * 128 + 1, 150 * 128 + 5, 163 * 128 + 19, 177 * 128 + 10
    defw    64 * 128 + 124, 79 * 128 + 105, 90 * 128 + 125, 104 * 128 + 119, 119 * 128 + 123, 152 * 128 + 117, 168 * 128 + 126, 180 * 128 + 108
logo:
    BINARY  "../build/data/logo.bin"
logo_end:
beach:
    BINARY  "../build/data/beach.bin"
beach_end:

    SECTION bss
n_actors:   defs 1
actors:     defs ACTORS * 3     ; video address, frame
n_stars:    defs 1              ; 0: no beach either
star_was:   defs 1              ; the one that is dim
way_at:     defs 1              ; how far the first walker is
idle_was:   defs 1              ; bit 3 of the tick last time, $FF: draw at once
idle_n:     defs 1
