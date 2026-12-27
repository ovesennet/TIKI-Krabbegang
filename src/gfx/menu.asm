; KRABBEGANG - gfx/menu.asm: the menu, the choice of level, how to play, and
; the screen for disk errors.
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    EXTERN  snd_play, snd_quiet
    PUBLIC  menu_main, menu_levels, menu_howto, disk_error, screen_reading, where
    EXTERN  music_go
    EXTERN  menu_logo, page, add_actor, move_first, print_big, skill_crabs
    EXTERN  print, print_centre, fill_lines, lb_start, lb_text, lb_num, linebuf, wait_key
    EXTERN  screen_help, help_foot, fcb, level_no, n_levels, sv_opened, sv_best
    EXTERN  T_VERSJON, T_M1, T_M2, T_M3, T_M4, T_MHJELP, T_G1, T_G2, T_G3, T_G4, T_VTITTEL, T_VHJELP
    EXTERN  T_BRETT3, T_BESTE, T_PROSENT, T_UPROVD, T_LAAST, T_STITTEL, T_SVIDERE, T_TILMENY, T_TILBAKE
    EXTERN  T_S1, T_S2, T_S3, T_S4, T_S5, T_S6, T_S7, T_S8, T_S9, T_S10, T_S11, T_S12
    EXTERN  T_DFEIL, T_DLES, T_DSJEKK, T_DIGJEN, T_DSLUTT, T_LESER

MENU_ITEMS  equ 4
MENU_LINE   equ 88              ; the first one; 16 lines apart
MENU_COL    equ 10
GRID_LINE   equ 36              ; the first group; 36 lines apart

    SECTION code_low
; menu_main: A = 0 play, 1 choose a level, 2 how to play, 3 quit.
menu_main:
    ld      a, STARS_ALL
    call    page
    call    menu_logo
    ld      hl, T_VERSJON
    ld      bc, 246 * 256 + $22
    call    print_centre
    ld      hl, T_MHJELP
    ld      bc, 236 * 256 + $33
    call    print_centre
    ld      a, (menu_at)        ; a crab shows the way
    ld      b, a
    call    item_crab
    xor     a
    call    add_actor
    ld      hl, menu_crabs      ; and others are about
mm_crab:
    ld      a, (hl)
    inc     hl
    cp      $FF
    jr      z, mm_ready
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    call    add_actor
    jr      mm_crab
mm_ready:
mm_draw:
    ld      a, (menu_at)
    ld      b, a
    call    item_crab
    call    move_first
    ld      b, 0
mm_item:
    push    bc
    ld      a, (menu_at)
    cp      b
    ld      c, $66
    jr      nz, mm_mark
    ld      c, $DD
mm_mark:
    call    item_line
    ld      e, MENU_COL * 4 + 8
    ld      a, b
    add     a, a
    ld      hl, menu_texts
    call    text_at
    call    print
    pop     bc
    inc     b
    ld      a, b
    cp      MENU_ITEMS
    jr      c, mm_item
mm_key:
    call    music_go            ; (it may have to be read, so the menu comes first)
    ld      a, 1
    ld      (where), a
    call    wait_key
    ld      hl, menu_at
    or      a
    ld      a, (hl)
    jr      z, mm_done
    call    last_key
    cp      1
    ld      a, MENU_ITEMS - 1
    jr      z, mm_done          ; BRYT: as the last item
    call    last_key
    cp      4
    jr      z, mm_up
    cp      5
    jr      nz, mm_key
    ld      a, (hl)
    inc     a
    cp      MENU_ITEMS
    jr      nc, mm_key
    ld      (hl), a
    jr      mm_draw
mm_up:
    ld      a, (hl)
    or      a
    jr      z, mm_key
    dec     (hl)
    jr      mm_draw
mm_done:
    push    af
    xor     a
    ld      (where), a
    pop     af
    ret
last_key:
    ld      a, (key_code)
    ret
text_at:                        ; HL = the text pointer at HL + A
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (hl)
    inc     hl
    ld      h, (hl)
    ld      l, a
    ret
item_line:                      ; DE = the video address of item B's mark
    ld      a, b                ; line * 128 + column * 4
    add     a, a
    add     a, a
    add     a, a
    add     a, MENU_LINE / 2
    ld      d, a
    ld      e, MENU_COL * 4
    ret
item_crab:                      ; ... and of its crab, two lines up: it is taller
    call    item_line
    dec     d
    ret
menu_crabs:                     ; frame, video address
    defb    FR_GLIDE + SLOW
    defw    72 * 128 + 24
    defb    FR_GLIDE + SLOW
    defw    108 * 128 + 116
    defb    FR_STOP + SLOW
    defw    142 * 128 + 24
    defb    FR_BUILD
    defw    86 * 128 + 104
    defb    $FF
menu_texts:
    defw    T_M1, T_M2, T_M3, T_M4

; menu_levels: choose level_no among the open ones. A = 0: chosen, 1: BRYT.
menu_levels:
    ld      a, STARS_FEW
    call    page
    ld      hl, T_VTITTEL
    ld      bc, 9 * 256 + 0
    call    print_big
    ld      hl, T_VHJELP
    ld      bc, 236 * 256 + $33
    call    print_centre
    ld      a, (level_no)       ; a crab at the chosen one
    call    cell_crab
    xor     a
    call    add_actor
    ld      b, 0                ; the groups' names
ml_group:
    ld      a, (n_levels)
    dec     a
    ld      c, b
    push    bc
    ld      b, -1
ml_tens:
    inc     b
    sub     10
    jr      nc, ml_tens
    ld      a, b                ; the last level's group
    pop     bc
    cp      b
    jr      c, ml_cells
    push    bc
    ld      a, b
    call    group_line
    ld      e, 2                ; a crab of its own for each group
    dec     d
    ld      hl, group_crabs
    ld      a, b
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (hl)
    call    add_actor
    inc     d
    ld      e, 8
    ld      a, b
    add     a, a
    ld      hl, group_texts
    call    text_at
    ld      c, $33
    call    print
    pop     bc
    inc     b
    ld      a, b
    cp      4
    jr      c, ml_group
ml_cells:
    ld      b, 0
ml_cell:
    push    bc
    ld      a, b
    call    level_cell
    pop     bc
    inc     b
    ld      a, (n_levels)
    cp      b
    jr      nz, ml_cell
    ld      a, 3
    ld      (where), a
ml_info:
    call    level_info
ml_key:
    call    wait_key
    ld      a, (key_code)
    or      a
    jr      z, ml_choose
    dec     a
    jr      z, ml_bryt
    ld      b, -1               ; left, right, up, down
    dec     a
    jr      z, ml_move
    ld      b, 1
    dec     a
    jr      z, ml_move
    ld      b, -10
    dec     a
    jr      z, ml_move
    ld      b, 10
ml_move:
    ld      a, (level_no)
    ld      c, a
    add     a, b
    ld      hl, n_levels
    cp      (hl)
    jr      nc, ml_key          ; (also below 0)
    ld      (level_no), a
    call    cell_crab
    call    move_first
    jr      ml_info
ml_choose:
    ld      a, (level_no)
    ld      hl, sv_opened
    cp      (hl)
    jr      nc, ml_locked
    xor     a
    jr      ml_done
ml_locked:
    call    snd_quiet           ; (instead of the key's own sound)
    call    snd_play
    defb    SFX_REFUSE
    jr      ml_key
ml_bryt:
    ld      a, (level_no)       ; do not leave a locked one chosen
    ld      hl, sv_opened
    cp      (hl)
    jr      c, ml_open
    ld      a, (hl)
    dec     a
    ld      (level_no), a
ml_open:
    ld      a, 1
ml_done:
    push    af
    xor     a
    ld      (where), a
    pop     af
    ret
group_line:                     ; A = group -> D * 256 = its line * 128. Keeps B
    add     a, a                ; x 18
    ld      d, a
    add     a, a
    add     a, a
    add     a, a
    add     a, d
    add     a, GRID_LINE / 2
    ld      d, a
    ret
group_texts:
    defw    T_G1, T_G2, T_G3, T_G4
group_crabs:
    defb    0, FR_WALK_G, FR_WALK_C, FR_WALK_CG

; cell_crab: DE = the video address of the crab that marks level A.
cell_crab:
    ld      c, -1
cc_group:
    inc     c
    sub     10
    jr      nc, cc_group
    add     a, 10
    ld      e, a                ; column 1 + 3 x place
    add     a, a
    add     a, e
    inc     a
    add     a, a
    add     a, a
    ld      e, a
    ld      a, c
    call    group_line
    ld      a, d                ; 12 lines below the name, less 2
    add     a, 5
    ld      d, a
    ret

; level_cell: draw level A's number. Grey: locked, white: open, yellow: won.
level_cell:
    ld      b, a
    ld      hl, linebuf
    inc     a
    ld      c, -1
lc_tens:
    inc     c
    sub     10
    jr      nc, lc_tens
    add     a, 10 + '0'
    ld      e, a
    ld      a, c
    or      a
    ld      (hl), ' '
    jr      z, lc_ones
    add     a, '0'
    ld      (hl), a
lc_ones:
    inc     hl
    ld      (hl), e
    inc     hl
    ld      (hl), 0
    ld      a, b
    call    cell_crab
    inc     d
    ld      a, e                ; right of where the crab may be
    add     a, 4
    ld      e, a
    ld      c, $22
    ld      a, (sv_opened)
    dec     a
    cp      b
    jr      c, lc_print
    ld      c, $DD
    call    best_of
    jr      z, lc_print
    ld      c, $88
lc_print:
    ld      hl, linebuf
    jp      print
best_of:                        ; B = level: A = its best result + 1, 0 and Z: none
    push    de
    ld      e, b
    ld      d, 0
    ld      hl, sv_best
    add     hl, de
    pop     de
    ld      a, (hl)
    or      a
    ret
level_info:                     ; a line about the chosen level
    ld      hl, PAPER * 257
    ld      de, 182 * 128
    ld      b, 8
    call    fill_lines
    call    lb_start
    ld      hl, T_BRETT3
    call    lb_text
    ld      a, (level_no)
    push    af
    inc     a
    call    lb_num
    pop     bc
    ld      a, (sv_opened)
    dec     a
    cp      b
    ld      hl, T_LAAST
    jr      c, li_text
    call    best_of
    ld      hl, T_UPROVD
    jr      z, li_text
    push    af
    ld      hl, T_BESTE
    call    lb_text
    pop     af
    dec     a
    call    lb_num
    ld      hl, T_PROSENT
li_text:
    call    lb_text
    ld      hl, linebuf
    ld      bc, 174 * 256 + $DD
    jp      print_centre

; menu_howto: two pages.
menu_howto:
    ld      a, STARS_FEW
    call    page
    ld      hl, T_STITTEL
    ld      bc, 9 * 256 + 0
    call    print_big
    ld      de, 172 * 128 + 6
    ld      hl, 16
    call    skill_crabs
    ld      hl, howto_rows
mh_row:
    ld      a, (hl)
    inc     hl
    or      a
    jr      z, mh_foot
    ld      b, a
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    push    hl
    ex      de, hl
    ld      c, $DD
    call    print_centre
    pop     hl
    jr      mh_row
mh_foot:
    ld      hl, T_SVIDERE
    ld      bc, 236 * 256 + $33
    call    print_centre
    ld      a, 4
    ld      (where), a
    call    wait_enter
    jr      nz, mh_done         ; BRYT
    ld      hl, T_TILMENY
    ld      (help_foot), hl
    call    screen_help
    ld      hl, T_TILBAKE
    ld      (help_foot), hl
    call    wait_enter
mh_done:
    xor     a
    ld      (where), a
    ret
wait_enter:                     ; Z: space bar, NZ: BRYT
    call    wait_key
    ld      a, (key_code)
    cp      2
    jr      nc, wait_enter
    or      a
    ret
howto_rows:
    defb    34
    defw    T_S1
    defb    44
    defw    T_S2
    defb    54
    defw    T_S3
    defb    64
    defw    T_S4
    defb    79
    defw    T_S5
    defb    89
    defw    T_S6
    defb    99
    defw    T_S7
    defb    109
    defw    T_S8
    defb    124
    defw    T_S9
    defb    134
    defw    T_S10
    defb    144
    defw    T_S11
    defb    154
    defw    T_S12
    defb    0

screen_reading:                 ; under the screen before a level
    ld      hl, PAPER * 257
    ld      de, 256 * 128
    ld      b, 20
    call    fill_lines
    ld      hl, T_LESER
    ld      bc, 236 * 256 + $33
    jp      print_centre

; disk_error: the file in fcb could not be read. A = 0: try again, 1: give up.
disk_error:
    ld      a, STARS_ALL
    call    page
    ld      hl, T_DFEIL
    ld      bc, 64 * 256 + 16
    call    print_big
    ld      a, FR_SHRUG + STILL
    ld      de, 138 * 128 + 62
    call    add_actor
    call    lb_start
    ld      hl, T_DLES
    call    lb_text
    ld      hl, linebuf - 1     ; its end
de_end:
    inc     hl
    ld      a, (hl)
    or      a
    jr      nz, de_end
    ex      de, hl
    ld      hl, fcb + 1
    ld      b, 8
de_name:
    ld      a, (hl)
    inc     hl
    and     $7F
    cp      ' '
    jr      z, de_skip
    ld      (de), a
    inc     de
de_skip:
    djnz    de_name
    ld      a, '.'
    ld      (de), a
    inc     de
    ld      b, 3
de_type:
    ld      a, (hl)
    inc     hl
    and     $7F
    ld      (de), a
    inc     de
    djnz    de_type
    xor     a
    ld      (de), a
    ld      hl, linebuf
    ld      bc, 100 * 256 + $DD
    call    print_centre
    ld      hl, T_DSJEKK
    ld      bc, 112 * 256 + $66
    call    print_centre
    ld      hl, T_DIGJEN
    ld      bc, 236 * 256 + $33
    call    print_centre
    ld      hl, T_DSLUTT
    ld      bc, 246 * 256 + $33
    call    print_centre
    ld      a, 5
    ld      (where), a
    call    wait_enter
    ld      hl, where
    ld      (hl), 0
    ret

    SECTION bss
where:      defs 1              ; for the tests: 1 menu, 2 before a level, 3 the
                                ; choice of level, 4 how to play, 5 disk error, 6 the title
menu_at:    defs 1
    PUBLIC  key_code
key_code:   defs 1              ; what wait_key returned last
