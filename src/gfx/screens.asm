; KRABBEGANG - gfx/screens.asm: the text screens before and after a level.
    INCLUDE "tiki.inc"
    PUBLIC  screen_before, screen_after, screen_help, help_foot
    EXTERN  save_failed, lv_skills
    EXTERN  page, page_clear, add_actor, print_big, skill_crabs, skill_frames
    EXTERN  print, print_centre, lb_start, lb_text, lb_num, linebuf, percent
    EXTERN  lv_name, lv_crabs, lv_save, lv_time, won
    EXTERN  level_no, more
    EXTERN  T_KLART, T_IKKELAG, T_IKKELAG2
    EXTERN  T_BRETT, T_BRETT2, T_VELG, T_ANTALL, T_REDD, T_PROSENT, T_TID_ER, T_MINUTTER, T_MINUTT, T_TRYKK
    EXTERN  T_HJELP1, T_HJELP2, T_HJELP3, T_HJELP4, T_HJELP5, T_HJELP6, T_HJELP7, T_BRA, T_IKKE, T_REDDET
    EXTERN  T_TRENGTE, T_IGJEN, T_NESTE, T_AVSLUTT, T_HJELP, T_TILBAKE, T_K1, T_F1, T_K2, T_F2
    EXTERN  T_K3, T_F3, T_K4, T_F4, T_K5, T_F5, T_K6, T_F6, T_K7, T_F7
    EXTERN  T_K8, T_F8, T_K9, T_F9, T_K10, T_F10, T_K11, T_F11, T_K12, T_F12
    EXTERN  T_K13, T_F13, T_K14, T_F14, T_K15, T_F15, T_K16, T_F16, T_K17, T_F17, T_K18, T_F18

    SECTION code_low
show_line:                      ; the line put together, B = line, C = ink
    ld      hl, linebuf
    jp      print_centre

screen_before:
    ld      a, STARS_FEW
    call    page
    call    lb_start
    ld      hl, T_BRETT
    call    lb_text
    ld      a, (level_no)
    inc     a
    call    lb_num
    ld      hl, T_BRETT2
    call    lb_text
    ld      hl, linebuf
    ld      bc, 10 * 256 + 0
    call    print_big
    ld      hl, lv_name
    ld      bc, 34 * 256 + $DD
    call    print_centre
    call    lb_start
    ld      hl, T_ANTALL
    call    lb_text
    ld      a, (lv_crabs)
    call    lb_num
    ld      bc, 50 * 256 + $66
    call    show_line
    call    lb_start
    ld      hl, T_REDD
    call    lb_text
    ld      a, (lv_save)
    call    lb_num
    ld      hl, T_PROSENT
    call    lb_text
    ld      bc, 60 * 256 + $66
    call    show_line
    call    lb_start
    ld      hl, T_TID_ER
    call    lb_text
    ld      hl, (lv_time)       ; whole minutes
    ld      de, 60
    xor     a
sb_min:
    inc     a
    sbc     hl, de
    jr      nz, sb_min
    push    af
    call    lb_num
    pop     af
    ld      hl, T_MINUTTER
    dec     a
    jr      nz, sb_minutes
    ld      hl, T_MINUTT
sb_minutes:
    call    lb_text
    ld      bc, 70 * 256 + $66
    call    show_line
    call    have_skills
    ld      hl, T_HJELP1
    ld      bc, 114 * 256 + $33
    call    print_centre
    ld      hl, T_HJELP2
    ld      bc, 124 * 256 + $33
    call    print_centre
    ld      hl, T_HJELP3
    ld      bc, 134 * 256 + $33
    call    print_centre
    ld      hl, T_HJELP4
    ld      bc, 144 * 256 + $33
    call    print_centre
    ld      hl, T_HJELP5
    ld      bc, 154 * 256 + $33
    call    print_centre
    ld      hl, T_HJELP6
    ld      bc, 164 * 256 + $33
    call    print_centre
    ld      hl, T_HJELP7
    ld      bc, 174 * 256 + $33
    call    print_centre
    ld      hl, T_VELG
    ld      bc, 246 * 256 + $66
    call    print_centre
    ld      hl, T_TRYKK
    ld      bc, 236 * 256 + $DD
    jp      print_centre

; have_skills: the skills this level has, as crabs using them, with how many.
have_skills:
    ld      hl, lv_skills       ; the row is centred: 8 bytes left for each
    ld      bc, 8 * 256 + 64
hs_count:
    ld      a, (hl)
    inc     hl
    or      a
    jr      z, hs_none
    ld      a, c
    sub     8
    ld      c, a
hs_none:
    djnz    hs_count
    ld      e, c
    ld      hl, lv_skills
    ld      bc, 8 * 256
hs_skill:                       ; E = byte column, C = skill
    ld      a, (hl)
    inc     hl
    or      a
    jr      z, hs_next
    push    hl
    push    bc
    push    de
    push    af
    ld      b, 0
    ld      hl, skill_frames
    add     hl, bc
    ld      a, e
    add     a, 6
    ld      e, a
    ld      d, 86 / 2
    ld      a, (hl)
    call    add_actor
    call    lb_start
    pop     af
    push    af
    call    lb_num
    pop     af
    pop     de
    push    de
    cp      10                  ; centred under it
    ld      a, e
    jr      nc, hs_two
    add     a, 2
hs_two:
    add     a, 4
    ld      e, a
    ld      d, 98 / 2
    ld      hl, linebuf
    ld      c, $DD
    call    print
    pop     de
    pop     bc
    pop     hl
    ld      a, e
    add     a, 16
    ld      e, a
hs_next:
    inc     c
    djnz    hs_skill
    ret

screen_after:
    ld      a, STARS_ALL
    call    page
    ld      a, (won)
    or      a
    ld      hl, T_BRA
    ld      bc, 56 * 256 + 0
    jr      nz, sa_head
    ld      hl, T_IKKE
    ld      c, 16
sa_head:
    call    print_big
    call    crowd
    call    lb_start
    ld      hl, T_REDDET
    call    lb_text
    call    percent
    call    lb_num
    ld      hl, T_PROSENT
    call    lb_text
    ld      bc, 120 * 256 + $DD
    call    show_line
    call    lb_start
    ld      hl, T_TRENGTE
    call    lb_text
    ld      a, (lv_save)
    call    lb_num
    ld      hl, T_PROSENT
    call    lb_text
    ld      bc, 132 * 256 + $66
    call    show_line
    ld      a, (more)           ; won the last one?
    ld      c, a
    ld      a, (won)
    sub     c
    jr      z, sa_saved
    ld      hl, T_KLART
    ld      bc, 24 * 256 + $88
    call    print_centre
sa_saved:
    ld      a, (won)
    ld      c, a
    ld      a, (save_failed)
    and     c
    jr      z, sa_next
    ld      hl, T_IKKELAG
    ld      bc, 154 * 256 + $44
    call    print_centre
    ld      hl, T_IKKELAG2
    ld      bc, 166 * 256 + $44
    call    print_centre
sa_next:
    ld      hl, T_IGJEN
    ld      a, (more)
    or      a
    jr      z, sa_again
    ld      hl, T_NESTE
sa_again:
    ld      bc, 236 * 256 + $33
    call    print_centre
    ld      hl, T_AVSLUTT
    ld      bc, 246 * 256 + $33
    jp      print_centre

; crowd: ten crabs, one for each 10 %: the ones that came home cheer. After a win
; there are fireworks, too.
crowd:
    call    percent
    ld      c, a
    ld      de, 94 * 128 + 15
    ld      b, 10
cr_crab:
    ld      a, c
    sub     10
    ld      c, a
    ld      a, FR_STOP + SLOW
    jr      nc, cr_add
    ld      c, 0
    ld      a, FR_SPLAT + STILL
cr_add:
    call    add_actor
    ld      a, e
    add     a, 10
    ld      e, a
    djnz    cr_crab
    ld      a, (won)
    or      a
    ret     z
    ld      a, FR_BURST + SLOW
    ld      de, 78 * 128 + 26
    call    add_actor
    ld      a, FR_BURST + SLOW
    ld      de, 78 * 128 + 98
    call    add_actor
    ld      a, FR_BURST
    ld      de, 42 * 128 + 12
    call    add_actor
    ld      a, FR_BURST
    ld      de, 40 * 128 + 112
    jp      add_actor

; screen_help: every key and what it does.
screen_help:
    call    page_clear
    ld      hl, T_HJELP
    ld      bc, 5 * 256 + 0
    call    print_big
    ld      de, 141 * 128 - 128 + 2     ; beside the skills
    ld      hl, 11 * 128
    call    skill_crabs
    ld      hl, help_rows
sh_row:
    ld      a, (hl)             ; line, key, what it does
    or      a
    jr      z, sh_end
    inc     hl
    ld      d, a
    ld      e, 0
    srl     d
    rr      e
    ld      a, e
    add     a, 8
    ld      e, a                ; DE = video address of the key
    ld      c, $DD
    call    sh_text
    push    hl
    ld      hl, 11 * 4
    add     hl, de
    ex      de, hl
    pop     hl
    ld      c, $66
    call    sh_text
    jr      sh_row
sh_end:
    ld      hl, (help_foot)
    ld      bc, 240 * 256 + $33
    jp      print_centre
sh_text:                        ; the text (HL) points to, at DE. HL += 2, keeps DE
    ld      a, (hl)
    inc     hl
    push    hl
    ld      h, (hl)
    ld      l, a
    push    de
    call    print
    pop     de
    pop     hl
    inc     hl
    ret

    SECTION data_low
help_foot:
    defw    T_TILBAKE           ; (the menu puts its own there for a while)
help_rows:
    defb    26
    defw    T_K1, T_F1
    defb    37
    defw    T_K2, T_F2
    defb    48
    defw    T_K3, T_F3
    defb    59
    defw    T_K4, T_F4
    defb    70
    defw    T_K5, T_F5
    defb    81
    defw    T_K6, T_F6
    defb    92
    defw    T_K18, T_F18
    defb    103
    defw    T_K7, T_F7
    defb    114
    defw    T_K8, T_F8
    defb    125
    defw    T_K9, T_F9
    defb    141
    defw    T_K10, T_F10
    defb    152
    defw    T_K11, T_F11
    defb    163
    defw    T_K12, T_F12
    defb    174
    defw    T_K13, T_F13
    defb    185
    defw    T_K14, T_F14
    defb    196
    defw    T_K15, T_F15
    defb    207
    defw    T_K16, T_F16
    defb    218
    defw    T_K17, T_F17
    defb    0
