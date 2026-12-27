; KRABBEGANG - gfx/panel.asm: text, and the panel under the view.
;
; The panel is a list of small items with a "dirty" byte each. panel_work draws
; one dirty item per call, so that no redraw holds up the cursor for long.
    INCLUDE "tiki.inc"
    PUBLIC  panel_hide, panel_all, panel_work, panel_plain, panel_off, panel_time
    PUBLIC  pn_items, pn_tempo, pn_ute, pn_hjemme, pn_tid, pn_name, pn_state, pn_buttons, pn_gauge, pn_ltempo
    PUBLIC  pn_ask, ask_wipe
    EXTERN  asking
    PUBLIC  bg_paper, glyph_of, glyph_buf
    PUBLIC  show_ms, print, print_centre, lb_start, lb_text, lb_num, linebuf
    EXTERN  vram_on, vram_off, font, fill_lines
    EXTERN  rate, n_out, percent, seconds, skill, skills, target, icons, paused, scroll, lv_door_x, lv_door_y

ROW1        equ 212 * 128
ROW2        equ 222 * 128

    SECTION code_high
; blit_glyph: glyph_buf (8 bytes) at video address DE, ink C (both nibbles),
; on black (pages) or panel blue: page_clear and panel_plain put it in bg_paper.
blit_glyph:
    ld      hl, glyph_buf
    ld      b, 8
    di
    call    vram_on
bg_line:
    push    bc
    ld      a, (hl)
    inc     hl
    push    hl
    ld      l, a
    ld      b, 4
bg_byte:
    xor     a                   ; two glyph bits -> nibble mask in H
    rl      l
    jr      nc, bg_l
    or      $0F
bg_l:
    rl      l
    jr      nc, bg_r
    or      $F0
bg_r:
    ld      h, a
    cpl
bg_paper:
    and     $EE                 ; (changed)
    push    af
    ld      a, h
    and     c
    ld      h, a
    pop     af
    or      h
    ld      (de), a
    inc     de
    djnz    bg_byte
    ld      hl, 124
    add     hl, de
    ex      de, hl
    pop     hl
    pop     bc
    djnz    bg_line
    call    vram_off
    ei
    ret
; blit_stage: C bytes x B lines from STAGE to video address DE.
blit_stage:
    ld      a, c
    ld      (bb_line + 1), a
    neg
    add     a, 32
    ld      (bb_from + 1), a
    add     a, 128 - 32
    ld      (bb_to + 1), a
    ld      hl, STAGE
    di
    call    vram_on
    ld      a, b
bb_line:
    ld      bc, 0
    ldir
bb_from:
    ld      c, 0
    add     hl, bc
    ex      de, hl
bb_to:
    ld      c, 0
    add     hl, bc
    ex      de, hl
    dec     a
    jr      nz, bb_line
    call    vram_off
    ei
    ret

    SECTION code_low
; print: HL = zero-terminated text, DE = video address, C = ink.
print:
    ld      a, (hl)
    or      a
    ret     z
    inc     hl
    push    hl
    push    de
    push    bc
    call    print_char
    pop     bc
    pop     de
    ld      hl, 4
    add     hl, de
    ex      de, hl
    pop     hl
    jr      print
print_char:                     ; A at DE, ink C
    push    de
    push    bc
    call    glyph_of
    pop     bc
    pop     de
    jp      blit_glyph
glyph_of:                       ; glyph_buf = character A
    sub     32
    ld      l, a
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      de, font
    add     hl, de
    ld      de, glyph_buf
    ld      bc, 8
    ldir
    ret
; print_centre: HL = text, B = line, C = ink.
print_centre:
    push    hl
    ld      d, 64 + 2
pr_len:
    dec     d
    dec     d
    ld      a, (hl)
    inc     hl
    or      a
    jr      nz, pr_len
    ld      e, d
    ld      d, b
    ld      a, e                ; DE = line * 128 + byte
    srl     d
    ld      e, 0
    rr      e
    or      e
    ld      e, a
    pop     hl
    jr      print

; A line put together from pieces: lb_start, then lb_text (HL) and lb_num (A).
lb_start:
    ld      hl, linebuf
    ld      (lb_at), hl
    ld      (hl), 0
    ret
lb_text:
    ld      de, (lb_at)
lt_loop:
    ld      a, (hl)
    ld      (de), a
    or      a
    jr      z, lt_done
    inc     hl
    inc     de
    jr      lt_loop
lt_done:
    ld      (lb_at), de
    ret
lb_num:
    ld      e, 0                ; no digit yet
    ld      c, 100
    call    ln_digit
    ld      c, 10
    call    ln_digit
    ld      c, 1
    ld      e, c                ; the last one always shows
ln_digit:
    ld      b, '0' - 1
ln_sub:
    inc     b
    sub     c
    jr      nc, ln_sub
    add     a, c
    ld      d, a
    ld      a, b
    cp      '0'
    jr      nz, ln_put
    ld      a, e
    or      a
    ld      a, d
    ret     z
ln_put:
    ld      a, b
    ld      e, 1
lb_char:                        ; A; keeps DE, returns A = D
    ld      hl, (lb_at)
    ld      (hl), a
    inc     hl
    ld      (hl), 0
    ld      (lb_at), hl
    ld      a, d
    ret
lb_space:                       ; pad with spaces to A characters
    ld      hl, linebuf
    ld      e, a
    ld      d, 0
    add     hl, de
    ld      de, (lb_at)
    or      a
    sbc     hl, de
    ret     z
    ret     c
    ld      b, l
    ex      de, hl
ls_loop:
    ld      (hl), ' '
    inc     hl
    djnz    ls_loop
    ld      (hl), 0
    ld      (lb_at), hl
    ret

; --- the panel ---------------------------------------------------------------------
panel_plain:                    ; border and empty panel
    ld      a, $EE
    ld      (bg_paper + 1), a
    ld      hl, $6666
    ld      de, 209 * 128
    ld      b, 1
    call    fill_lines
    ld      hl, $5555
    ld      de, 210 * 128
    ld      b, 1
    call    fill_lines
panel_hide:                     ; plain, for scrolling
    ld      a, 1
    ld      (panel_off), a
    ld      hl, $EEEE
    ld      de, 256 * 128
    ld      b, 46
    jp      fill_lines
panel_all:                      ; draw all of it again, bit by bit
    xor     a
    ld      (panel_off), a
    ld      hl, pn_items
    ld      b, PN_COUNT
pa_loop:
    ld      (hl), 1
    inc     hl
    djnz    pa_loop
    ret
; panel_work: draw one dirty item. Z: there was none.
panel_work:
    ld      a, (panel_off)
    xor     1
    ret     z
    ld      hl, pn_items
    ld      b, PN_COUNT
pw_find:
    ld      a, (hl)
    or      a
    jr      nz, pw_draw
    inc     hl
    djnz    pw_find
    ret
pw_draw:
    ld      (hl), 0
    ld      a, PN_COUNT
    sub     b
    jr      z, pw_go
    cp      5                   ; the question is where these belong; they are
    jr      nc, pw_go           ; drawn again after it
    ld      c, a
    ld      a, (asking)
    or      a
    ret     nz
    ld      a, c
pw_go:
    ld      hl, pw_done
    push    hl
    cp      PN_TEXTS
    jp      nc, draw_button
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, pw_jump
    add     hl, de
    ld      a, (hl)
    inc     hl
    ld      h, (hl)
    ld      l, a
    call    lb_start_hl
    jp      (hl)
pw_done:
    or      1
    ret
lb_start_hl:
    push    hl
    call    lb_start
    pop     hl
    ret
pw_jump:
    defw    it_ask, it_name, it_state, it_tempo, il_tempo
    defw    it_ute, it_hjemme, it_tid, il_ute, il_hjemme, il_tid, it_gauge

it_ask:                         ; "blow them all up?", or blanks when it is over
    ld      a, (asking)
    or      a
    ld      hl, T_ALLE
    jr      nz, ia_show
    ld      hl, ask_wipe
    ld      a, (hl)
    or      a
    ret     z
    ld      (hl), 0
    ld      hl, pn_name
    ld      b, 4
ia_again:
    ld      (hl), 1
    inc     hl
    djnz    ia_again
    ld      hl, pn_ask          ; an empty text
ia_show:
    call    lb_text
    ld      a, 28
    call    lb_space
    ld      de, ROW1 + 2
    ld      c, $88
    jp      pn_show
it_name:
    ld      a, (skill)
    call    skill_text
    call    lb_text
    ld      a, 6
    call    lb_space
    ld      de, ROW1 + 2
    ld      c, $88
    jr      pn_show
it_state:                       ; what the crab under the cursor does
    ld      a, (show_ms)
    or      a
    jr      nz, is_ms
    ld      a, (target)
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, state_texts
    add     hl, de
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    ex      de, hl
    call    lb_text
    jr      is_show
is_ms:
    ld      a, (last_ms)
    call    lb_num
    ld      hl, txt_ms
    call    lb_text
is_show:
    ld      a, 6
    call    lb_space
    ld      de, ROW1 + 30
    jr      pn_white
it_tempo:
    ld      a, (paused)
    or      a
    ld      a, (rate)
    call    z, lb_num           ; (blank while the label says PAUSE)
    ld      a, 2
    call    lb_space
    ld      de, ROW1 + 98
    jr      pn_white
it_ute:
    ld      a, (n_out)
    call    lb_num
    ld      a, 2
    call    lb_space
    ld      de, ROW2 + 16
    jr      pn_white
it_hjemme:
    call    percent
    call    lb_num
    ld      a, '%'
    call    lb_char
    ld      a, 4
    call    lb_space
    ld      de, ROW2 + 56
pn_white:
    ld      c, $DD
pn_show:
    ld      hl, linebuf
    jp      print
it_tid:
    ld      hl, (seconds)
    ld      de, 60
    ld      a, -1
    or      a
id_min:
    inc     a
    sbc     hl, de
    jr      nc, id_min
    add     hl, de
    push    hl
    call    lb_num
    ld      a, ':'
    call    lb_char
    pop     hl
    ld      a, l
    ld      e, 1                ; both digits
    ld      c, 10
    call    ln_digit
    ld      c, 1
    call    ln_digit
    ld      hl, (seconds)       ; the last half minute in coral
    ld      de, -30
    add     hl, de
    ld      de, ROW2 + 94
    jr      c, pn_white
    ld      c, $44
    jr      pn_show
il_tempo:
    ld      de, ROW1 + 76
    ld      hl, T_PAUSE
    ld      a, (paused)
    or      a
    ld      c, $88
    jp      nz, print
    ld      hl, T_TEMPO
    jr      il_show
il_ute:
    ld      hl, T_UTE
    ld      de, ROW2 + 2
    jr      il_show
il_hjemme:
    ld      hl, T_HJEMME
    ld      de, ROW2 + 30
    jr      il_show
il_tid:
    ld      hl, T_TID
    ld      de, ROW2 + 80
il_show:
    ld      c, $66
    jp      print

; The gauge: the whole level, 1 line for 32, with the part in the view light
; and a yellow mark at the hut.
it_gauge:
    ld      hl, STAGE
    ld      c, 18
    ld      a, $CC              ; frame, 10 bytes x 18 lines
ig_line:
    ld      b, 10
ig_byte:
    ld      (hl), a
    inc     hl
    djnz    ig_byte
    ld      de, 32 - 10
    add     hl, de
    dec     c
    jr      nz, ig_line
    ld      hl, (scroll)
    call    ig_scale
    ld      d, a                ; D = first light line
    ld      hl, STAGE + 32 + 1
    ld      c, 0
ig_row:
    ld      a, c
    sub     d
    cp      7
    ld      a, $66
    jr      c, ig_fill
    ld      a, $11
ig_fill:
    ld      b, 8
ig_cell:
    ld      (hl), a
    inc     hl
    djnz    ig_cell
    ld      a, l
    add     a, 32 - 8
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    inc     c
    ld      a, c
    cp      16
    jr      c, ig_row
    ld      hl, (lv_door_y)     ; the hut, where it is across the level, too
    call    ig_scale
    ld      l, a
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      a, (lv_door_x)      ; 0-127 to 0-7
    rrca
    rrca
    rrca
    rrca
    and     7
    ld      e, a
    ld      d, 0
    add     hl, de
    ld      de, STAGE + 32 + 1
    add     hl, de
    ld      (hl), $88
    ld      de, ROW1 + 116
    ld      bc, 18 * 256 + 10
    jp      blit_stage
ig_scale:                       ; A = HL / 32
    ld      a, l
    rlca
    rlca
    rlca
    and     7
    ld      l, a
    ld      a, h
    add     a, a
    add     a, a
    add     a, a
    or      l
    ret

skill_text:                     ; A = skill -> HL = its name
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, skill_texts
    add     hl, de
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    ex      de, hl
    ret

; draw_button: A - PN_TEXTS = skill: icon, count and key, put together in STAGE.
draw_button:
    sub     PN_TEXTS
    ld      (bt_n), a
    ld      hl, skill
    cp      (hl)
    ld      bc, $1122           ; B = face, C = edge
    ld      d, $66              ; the key's colour
    jr      nz, bt_face
    ld      bc, $5588
    ld      d, $88
bt_face:
    ld      a, d
    ld      (bt_key), a
    ld      hl, STAGE
    ld      a, c
    call    bt_row
    ld      e, 19
bt_line:
    ld      a, b
    call    bt_row
    dec     e
    jr      nz, bt_line
    ld      a, c
    call    bt_row
    ; edges: the outer pixel on each side
    ld      hl, STAGE + 32
    ld      e, 19
bt_edge:
    ld      a, b
    and     $F0
    ld      d, a
    ld      a, c
    and     $0F
    or      d
    ld      (hl), a
    ld      a, l
    add     a, 13
    ld      l, a
    ld      a, b
    and     $0F
    ld      d, a
    ld      a, c
    and     $F0
    or      d
    ld      (hl), a
    push    de
    ld      de, 32 - 13
    add     hl, de
    pop     de
    dec     e
    jr      nz, bt_edge
    ld      a, b
    ld      (bt_paper), a
    ; icon: 4 bytes x 8 lines
    ld      a, (bt_n)
    ld      l, a
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      de, icons
    add     hl, de
    ld      de, STAGE + 3 * 32 + 2
    ld      b, 8
bt_icon:
    push    bc
    ld      b, 4
bt_ibyte:
    ld      a, (hl)
    call    bt_put
    inc     hl
    inc     de
    djnz    bt_ibyte
    ld      a, e
    add     a, 28
    ld      e, a
    adc     a, d
    sub     e
    ld      d, a
    pop     bc
    djnz    bt_icon
    ; count, white or grey
    ld      hl, skills
    ld      a, (bt_n)
    ld      e, a
    ld      d, 0
    add     hl, de
    ld      a, (hl)
    ld      c, $DD
    or      a
    jr      nz, bt_some
    ld      c, $22
bt_some:
    ld      b, -1
bt_tens:
    inc     b
    sub     10
    jr      nc, bt_tens
    add     a, 10
    push    af
    ld      a, b
    ld      de, STAGE + 5 * 32 + 8
    call    small_digit
    pop     af
    ld      de, STAGE + 5 * 32 + 10
    call    small_digit
    ld      a, (bt_key)
    ld      c, a
    ld      a, (bt_n)
    inc     a
    ld      de, STAGE + 13 * 32 + 6
    call    small_digit
    ld      a, (bt_n)           ; to byte n * 16 + 1, line 233
    rlca
    rlca
    rlca
    rlca
    inc     a
    ld      l, a
    ld      h, 0
    ld      de, 233 * 128
    add     hl, de
    ex      de, hl
    ld      bc, 21 * 256 + 14
    jp      blit_stage
bt_row:                         ; A in 14 bytes at HL, on to the next row
    ld      d, 14
br_loop:
    ld      (hl), a
    inc     hl
    dec     d
    jr      nz, br_loop
    push    bc
    ld      bc, 32 - 14
    add     hl, bc
    pop     bc
    ret
bt_put:                         ; A at (DE), the face where it is 0
    push    hl
    push    bc
    ld      c, a
    ld      l, a
    ld      h, NMASK / 256
    ld      a, (bt_paper)
    and     (hl)
    or      c
    ld      (de), a
    pop     bc
    pop     hl
    ret
small_digit:                    ; A = 0-9, 3x5 pixels at DE, colour C
    ld      l, a
    add     a, a
    add     a, a
    add     a, l
    ld      l, a
    ld      h, 0
    push    de
    ld      de, digits
    add     hl, de
    pop     de
    ld      b, 5
sd_line:
    push    bc
    ld      a, (hl)             ; bits 2-0 = pixels
    inc     hl
    ld      b, a
    xor     a
    bit     2, b
    jr      z, sd_1
    or      $0F
sd_1:
    bit     1, b
    jr      z, sd_2
    or      $F0
sd_2:
    and     c
    call    bt_put
    inc     de
    xor     a
    bit     0, b
    jr      z, sd_3
    ld      a, $0F
sd_3:
    and     c
    call    bt_put
    ld      a, e
    add     a, 31
    ld      e, a
    adc     a, d
    sub     e
    ld      d, a
    pop     bc
    djnz    sd_line
    ret

; panel_time: A = milliseconds of work per step (shown after the T key).
panel_time:
    ld      (last_ms), a
    ld      a, (show_ms)
    or      a
    ret     z
    ld      (pn_state), a
    ret

    SECTION data_low
    INCLUDE "../build/data/text.inc"
    PUBLIC  T_M1, T_M2, T_M3, T_M4, T_MHJELP, T_VTITTEL, T_VHJELP, T_G1, T_G2, T_G3
    PUBLIC  T_G4, T_BRETT3, T_BESTE, T_UPROVD, T_LAAST, T_LESER, T_STITTEL, T_S1, T_S2, T_S3
    PUBLIC  T_S4, T_S5, T_S6, T_S7, T_S8, T_S9, T_S10, T_S11, T_S12, T_SVIDERE
    PUBLIC  T_TILMENY, T_DFEIL, T_DLES, T_DSJEKK, T_DIGJEN, T_DSLUTT, T_IKKELAG, T_IKKELAG2, T_KLART
    PUBLIC  T_VERSJON
    PUBLIC  T_BRETT, T_BRETT2, T_VELG, T_ANTALL, T_REDD, T_PROSENT, T_TID_ER, T_MINUTTER, T_MINUTT, T_TRYKK
    PUBLIC  T_HJELP1, T_HJELP2, T_HJELP3, T_HJELP4, T_HJELP5, T_HJELP6, T_HJELP7, T_BRA, T_IKKE, T_REDDET
    PUBLIC  T_TRENGTE, T_IGJEN, T_NESTE, T_AVSLUTT, T_HJELP, T_TILBAKE, T_K1, T_F1, T_K2, T_F2
    PUBLIC  T_K3, T_F3, T_K4, T_F4, T_K5, T_F5, T_K6, T_F6, T_K7, T_F7
    PUBLIC  T_K8, T_F8, T_K9, T_F9, T_K10, T_F10, T_K11, T_F11, T_K12, T_F12
    PUBLIC  T_K13, T_F13, T_K14, T_F14, T_K15, T_F15, T_K16, T_F16, T_K17, T_F17, T_K18, T_F18
txt_ms:     defm " MS", 0
skill_texts:
    defw    T_E1, T_E2, T_E3, T_E4, T_E5, T_E6, T_E7, T_E8
state_texts:                    ; by crab state
    defw    T_INGEN, T_GAR, T_FALLER, T_E4, T_E8, T_E5, T_FERDIG, T_E1, T_E6, T_E7
    defw    T_INGEN, T_HJEMME, T_INGEN, T_INGEN
digits:                         ; 3 x 5
    defb    7,5,5,5,7, 2,6,2,2,7, 7,1,7,4,7, 7,1,7,1,7, 5,5,7,1,1
    defb    7,4,7,1,7, 7,4,7,5,7, 7,1,1,2,2, 7,5,7,5,7, 7,5,7,1,7

    SECTION bss
pn_items:                       ; 1 = to be drawn; in the order of pw_jump
pn_ask:     defs 1
pn_name:    defs 1
pn_state:   defs 1
pn_tempo:   defs 1
pn_ltempo:  defs 1
pn_ute:     defs 1
pn_hjemme:  defs 1
pn_tid:     defs 1
pn_labels:  defs 3
pn_gauge:   defs 1
pn_buttons: defs 8
PN_TEXTS    equ 12
PN_COUNT    equ 20
ask_wipe:   defs 1              ; 1: the question is still on the screen
panel_off:  defs 1              ; 1 while scrolling
show_ms:    defs 1
last_ms:    defs 1
glyph_buf:  defs 8
lb_at:      defs 2
linebuf:    defs 34
bt_n:       defs 1
bt_key:     defs 1
bt_paper:   defs 1
