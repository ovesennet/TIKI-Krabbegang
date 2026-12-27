; KRABBEGANG - game/skills.asm: the crab under the cursor, and giving skills.
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    EXTERN  snd_play
    PUBLIC  pick, give, give_to, target_step, skill, target, cur_wx, cur_wy, cur_draw
    PUBLIC  cur_view, follow_step, next_crab, lock, tab_at
    EXTERN  crabs, n_stops, n_fuse, va_x, skills, cur_x, cur_v, cur_col, scroll, draw_box
    EXTERN  pn_state, pn_buttons

COL_NONE    equ $22             ; cursor: no crab here can take the skill
COL_CAN     equ $DD

    SECTION code_low
; can_take: IX = crab: NZ if it can take the selected skill, whatever the count.
can_take:
    ld      a, (ix + 0)
    ld      hl, takes
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (ix + 13)        ; not what it has already
    cpl
    and     (hl)
    ld      c, a
    ld      a, (skill)
    inc     a
    ld      b, a
    xor     a
    scf
ct_bit:
    rla
    djnz    ct_bit
    and     c
    ret
takes:                          ; by state: a bit for each skill, as numbered
    defb    0
    defb    $FF                                             ; walking
    defb    1 << SK_CLIMB | 1 << SK_GLIDE | 1 << SK_POP     ; falling
    defb    1 << SK_POP                                     ; Stop
    defb    $FF ^ (1 << SK_DIG)                             ; working: any other
    defb    $FF ^ (1 << SK_BUILD)
    defb    $FF                                             ; out of planks
    defb    1 << SK_GLIDE | 1 << SK_POP                     ; climbing
    defb    $FF ^ (1 << SK_BORE)
    defb    $FF ^ (1 << SK_MINE)
    defb    0, 0, 0, 0

; pick: IX = the crab nearest the cursor, those that can take the skill first.
; A = its score: 0-63 can take it, 64-127 cannot, 255 no crab here.
pick:
    call    lock_crab           ; following one: that one
    jr      z, pk_free
    call    can_take
    ld      a, 0
    ret     nz
    ld      a, 64
    ret
pk_free:
    ld      a, 255
    ld      (pk_best), a
    ld      a, (cur_x)          ; C = the lowest x that is near enough
    sub     3
    ld      c, a
    ld      hl, va_x
    ld      b, NCRAB
pk_loop:
    ld      a, (hl)
    sub     c
    cp      9
    call    c, pk_near
    inc     l
    djnz    pk_loop
    ld      ix, (pk_crab)
    ld      a, (pk_best)
    ret
pk_near:                        ; A = x distance + 4, HL -> its va_x
    push    bc
    sub     4
    jr      nc, pk_dx
    neg
pk_dx:
    add     a, a
    ld      e, a
    ld      d, l                ; D = crab number
    set     5, l
    ld      b, (hl)             ; its top line in the view, 0 = not there
    res     5, l
    ld      a, b
    or      a
    jr      z, pk_no
    ld      a, (cur_v)          ; the cursor's middle against the crab's
    inc     a
    sub     b
    jr      nc, pk_dy
    neg
pk_dy:
    cp      10
    jr      nc, pk_no
    add     a, e
    ld      e, a
    push    hl
    ld      l, d                ; its record
    ld      h, 0
    ld      d, h
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      bc, crabs
    add     hl, bc
    push    hl
    pop     ix
    ld      a, (ix + 0)
    or      a
    jr      z, pk_pop
    call    can_take
    ld      a, e
    jr      nz, pk_can
    add     a, 64
pk_can:
    ld      hl, pk_best
    cp      (hl)
    jr      nc, pk_pop
    ld      (hl), a
    ld      (pk_crab), ix
pk_pop:
    pop     hl
pk_no:
    pop     bc
    ret

; lock_crab: IX = the crab the cursor follows. Z: none.
lock_crab:
    ld      a, (lock)
    or      a
    ret     z
    dec     a
; crab_at: IX = crab number A. Returns NZ.
crab_at:
    ld      l, a
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      de, crabs
    add     hl, de
    push    hl
    pop     ix
    or      1
    ret

; next_crab: for TAB: IX, A = the next crab in the view that can take the
; selected skill, or if there is none, the next anywhere. Z: none at all.
next_crab:
    ld      e, 1                ; first only those in the view
    call    nc_search
    ret     nz
    ld      e, 0
nc_search:
    ld      a, (tab_at)
    ld      d, a
    ld      b, NCRAB
nc_loop:
    ld      a, d
    inc     a
    and     NCRAB - 1
    ld      d, a
    push    bc
    push    de
    call    crab_at
    call    can_take
    pop     de
    pop     bc
    jr      z, nc_next
    ld      a, e
    or      a
    jr      z, nc_found
    ld      hl, va_x + NCRAB    ; va_y
    ld      a, l
    add     a, d
    ld      l, a
    ld      a, (hl)
    or      a
    jr      nz, nc_found
nc_next:
    djnz    nc_loop
    ret                         ; (Z from the test that failed)
nc_found:
    ld      a, d
    ld      (tab_at), a
    ld      b, a
    or      1
    ld      a, b
    ret

; follow_step: put the cursor on the crab it follows. Runs right after the
; crabs have moved, so that the crab and the cursor are drawn together.
follow_step:
    call    lock_crab
    ret     z
    ld      a, (ix + 0)
    or      a
    jr      nz, fo_there
    ld      (lock), a           ; it is gone
    ret
fo_there:
    ld      a, (ix + 1)
    sub     1
    jr      nc, fo_x
    xor     a
fo_x:
    cp      CUR_MAX_X + 1
    jr      c, fo_x1
    ld      a, CUR_MAX_X
fo_x1:
    ld      c, a
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, -10
    add     hl, de
    res     0, l                ; cursor lines are even
    ld      a, (cur_wx)
    cp      c
    jr      nz, fo_move
    ld      de, (cur_wy)
    push    hl
    or      a
    sbc     hl, de
    pop     hl
    ret     z
fo_move:
    ld      a, c
    ld      (cur_wx), a
    ld      (cur_wy), hl
    jp      cur_draw

; give: the selected skill to the crab under the cursor. Carry: not possible.
give:
    call    pick
    cp      64
    ccf
    call    nc, give_to
    ret     nc
    call    snd_play
    defb    SFX_REFUSE
    ret
; give_to: ... to crab IX.
give_to:
    call    gv_try
    ret     c
    call    snd_play
    defb    SFX_SKILL
    ret
gv_try:
    ld      a, (skill)
    ld      e, a
    ld      d, 0
    ld      hl, skills
    add     hl, de
    ld      a, (hl)
    or      a
    scf
    ret     z                   ; none left
    push    hl
    call    can_take
    pop     hl
    scf
    ret     z
    dec     (hl)
    ld      hl, pn_buttons
    add     hl, de
    ld      (hl), 1
    ld      a, e
    cp      SK_STOP
    jr      nc, gv_work
    or      a                   ; Climb, Glide or Pop: it goes on as before
    jr      z, gv_climb
    dec     a
    jr      z, gv_glide
    set     SK_POP, (ix + 13)
    ld      (ix + 14), FUSE
    ld      hl, n_fuse          ; level_over looks before crabs_step counts again
    inc     (hl)
    ret                         ; (carry is clear)
gv_climb:
    set     SK_CLIMB, (ix + 13)
    ret
gv_glide:
    set     SK_GLIDE, (ix + 13)
    ret
gv_work:
    jr      nz, gv_state
    ld      a, 1
    ld      (n_stops), a
gv_state:
    ld      hl, works - SK_STOP
    add     hl, de
    ld      a, (hl)
    ld      (ix + 0), a
    ld      (ix + 5), 0
    ld      (ix + 12), 12       ; planks
    or      a
    ret
works:
    defb    ST_STOP, ST_BUILD, ST_BORE, ST_MINE, ST_DIG

; target_step: after each step: which crab is under the cursor now? Shows its
; state in the panel and turns the cursor white when it can take the skill.
target_step:
    call    pick
    ld      c, ST_NONE
    ld      b, COL_NONE
    cp      255
    jr      z, tg_have
    ld      c, (ix + 0)
    cp      64
    jr      nc, tg_have
    ld      b, COL_CAN
tg_have:
    ld      hl, target
    ld      a, c
    cp      (hl)
    jr      z, tg_colour
    ld      (hl), a
    ld      a, 1
    ld      (pn_state), a
tg_colour:
    ld      hl, cur_col
    ld      a, (hl)
    cp      b
    ret     z
    or      a
    ret     z                   ; switched off by a test
    ld      (hl), b
    ; on to cur_draw
; cur_draw: the cursor's picture is at byte cur_x, view line cur_v; it belongs
; at (cur_wx, cur_wy). Redraw both places, at once if they are near each other.
cur_draw:
    ld      a, (cur_x)
    ld      (cd_oldx), a
    ld      a, (cur_v)
    ld      (cd_oldv), a
    ld      a, (cur_wx)
    ld      (cur_x), a
    call    cur_view
    ld      (cur_v), a
    ld      d, a                ; D, B = new line, byte; E, C = old
    ld      a, (cur_x)
    ld      b, a
    ld      a, (cd_oldx)
    ld      c, a
    ld      a, (cd_oldv)
    ld      e, a
    cp      CUR_HIDDEN
    jr      z, cd_new
    ld      a, d
    cp      CUR_HIDDEN
    jr      z, cd_old
    sub     e
    add     a, 10
    cp      21
    jr      nc, cd_both
    ld      a, b
    sub     c
    add     a, 8
    cp      17
    jr      nc, cd_both
    ld      a, d                ; near: E, C = the least, D, B = the most
    cp      e
    jr      nc, cd_y
    ld      d, e
    ld      e, a
cd_y:
    ld      a, b
    cp      c
    jr      nc, cd_box
    ld      b, c
    ld      c, a
cd_box:                         ; from E, C to D, B, and the cursor's size
    ld      a, b
    add     a, CUR_W
    ld      b, a
    ld      a, d
    add     a, CUR_H
    cp      BIAS + VIEW_H + 1
    jr      c, cd_bottom
    ld      a, BIAS + VIEW_H
cd_bottom:
    ld      d, a
    ld      a, e
    cp      BIAS
    jr      nc, cd_top
    ld      e, BIAS
cd_top:
    ld      a, e
    cp      d
    jp      c, draw_box
    ret
cd_both:
    push    bc
    push    de
    call    cd_old
    pop     de
    pop     bc
cd_new:
    ld      a, d
    cp      CUR_HIDDEN
    ret     z
    ld      e, d
    ld      c, b
    jr      cd_box
cd_old:
    ld      d, e
    ld      b, c
    jr      cd_box
; cur_view: A = the view line, + BIAS, where the cursor belongs.
cur_view:
    ld      hl, (cur_wy)
    ld      de, (scroll)
    or      a
    sbc     hl, de
    ld      de, BIAS
    add     hl, de
    ld      a, h
    or      a
    jr      nz, cv_out
    ld      a, l
    cp      BIAS + VIEW_H
    ret     c
cv_out:
    ld      a, CUR_HIDDEN
    ret

    SECTION bss
skill:      defs 1              ; selected, 0-7
target:     defs 1              ; state of the crab under the cursor
cur_wx:     defs 1              ; the cursor: left byte ...
cur_wy:     defs 2              ; ... and top line in the level
cd_oldx:    defs 1
cd_oldv:    defs 1
lock:       defs 1              ; the crab the cursor follows, + 1; 0 = none
tab_at:     defs 1              ; the last one TAB found
pk_best:    defs 1
pk_crab:    defs 2
