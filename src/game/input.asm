; KRABBEGANG - game/input.asm: keys, cursor and scrolling, on their own clock.
;
; poll is called between compose boxes and while waiting for the next step, so
; the cursor and the view keep moving evenly while crabs are drawn. Every 2
; ticks (~32 ms) it moves the cursor 2 pixels, or 4 once a key has been held a
; while. Near the top or bottom of the view, the view moves instead.
; The panel is plain while the view moves: a scroll shifts it too, and only a
; plain one can be put back fast enough not to be seen.
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    EXTERN  snd_play, snd_mute
    INCLUDE "plat/keys.inc"
    PUBLIC  poll, input_init, wait_key, wait_help, request, paused, fast, asking
    EXTERN  where, page_idle, key_code, pop_all, pn_ask, ask_wipe
    EXTERN  kbd_scan, kbd_test, kbd_matrix, tick_count, scroll, scroll_hw, view_shift
    EXTERN  make_strip, show_strip, panel_hide, panel_all, panel_work, panel_off, t_scroll
    EXTERN  cur_wx, cur_wy, cur_v, cur_draw, cur_view, lock, next_crab, follow_step, draw_view, view_again, t_fast, pn_gauge, cur_col, skill, give
    EXTERN  rate, lv_rate, pn_tempo, pn_ltempo, pn_name, pn_state, pn_buttons, show_ms

SCROLL_MAX  equ 512 - VIEW_H
EDGE        equ 48              ; the view moves when the cursor is this near
POLL_TICKS  equ 2
FAST_AFTER  equ 8               ; polls held before 4 pixels at a time
ASK_TIME    equ 125             ; polls to press S again: 4 s
SHOW_AFTER  equ 6               ; polls at rest before the panel returns
TAP         equ 4               ; polls + or - is held before F makes it faster

    SECTION code_low
input_init:
    xor     a
    ld      (request), a
    ld      (in_held), a
    ld      (in_still), a
    ld      (paused), a
    ld      (asking), a
    ld      (ask_wipe), a
    ld      (fast), a
    ld      (lock), a
    ld      (fw_on), a
    ld      a, (tick_count)
    ld      (in_due), a
    call    kbd_scan            ; keys already down do not count
    jp      keep_keys

poll:
    ld      hl, in_due
    ld      a, (tick_count)
    sub     (hl)
    ret     m
    ld      a, (tick_count)
    add     a, POLL_TICKS
    ld      (hl), a
    ld      hl, asking          ; the question stands for a while
    ld      a, (hl)
    or      a
    jr      z, pl_scan
    dec     (hl)
    call    z, ask_over
pl_scan:
    call    kbd_scan
    ld      hl, t_scroll
    or      (hl)
    ld      hl, t_fast
    or      (hl)
    ld      hl, in_busy         ; no key down, now or last time: nothing to do
    ld      b, (hl)
    ld      (hl), a
    or      b
    jr      nz, pl_busy
    ld      (in_held), a
    ld      (fast), a
    call    follow_view
    jp      panel_work
pl_busy:
    ld      a, KEY_DOWN         ; D = down - up, E = right - left
    call    is_down
    ld      c, a
    ld      a, KEY_UP
    call    is_down
    ld      b, a
    ld      a, c
    sub     b
    ld      d, a
    ld      a, (t_scroll)       ; the tests' key
    or      a
    jr      z, pl_dy
    ld      d, a
pl_dy:
    ld      a, KEY_RIGHT
    call    is_down
    ld      c, a
    ld      a, KEY_LEFT
    call    is_down
    ld      b, a
    ld      a, c
    sub     b
    ld      e, a
    or      d
    ld      hl, in_held
    jr      nz, pl_speed
    ld      (hl), 0
    call    follow_view
    jr      pl_keys
pl_speed:                       ; an arrow: the cursor lets go of its crab
    xor     a
    ld      (lock), a
    ld      a, (hl)
    cp      FAST_AFTER
    ld      b, 4
    jr      nc, pl_move
    inc     (hl)
    ld      b, 2
pl_move:
    ld      a, e
    or      a
    call    nz, move_x
    xor     a
    ld      (in_n), a
    ld      a, d
    or      a
    call    nz, move_y
    ld      a, (in_n)
    or      a
    jr      z, pl_noscroll
    call    scroll_view         ; draws the cursor too
    jr      pl_keys
pl_noscroll:
    call    cur_draw
    call    at_rest
pl_keys:
    call    keys
    call    keep_keys
    jp      panel_work

; is_down: A = key -> 1 or 0. Keeps C, DE.
is_down:
    call    kbd_test
    ret     z
    ld      a, 1
    ret

move_x:                         ; A = 1 / -1, B = pixels. Keeps B, DE.
    ld      c, b
    srl     c                   ; bytes
    dec     a
    ld      a, (cur_wx)
    jr      nz, mx_left
    add     a, c
    cp      CUR_MAX_X + 1
    jr      c, mx_set
    ld      a, CUR_MAX_X
    jr      mx_set
mx_left:
    sub     c
    jr      nc, mx_set
    xor     a
mx_set:
    ld      (cur_wx), a
    ret

; move_y: A = 1 / -1, B = lines (all positions are even): moves cur_wy, and
; sets in_n to the lines the view must move.
move_y:
    dec     a
    jr      nz, my_up
    ld      hl, CUR_MAX_Y       ; no further than the level's end
    ld      de, (cur_wy)
    or      a
    sbc     hl, de
    call    at_most
    ret     z
    ld      l, b
    ld      h, 0
    add     hl, de
    ld      (cur_wy), hl
    ld      de, (scroll)
    or      a
    sbc     hl, de
    ret     c                   ; above the view (after following a crab)
    ld      a, l
    cp      VIEW_H - EDGE - CUR_H + 1
    ret     c
    ld      hl, SCROLL_MAX
    or      a
    sbc     hl, de
    call    at_most
    ld      a, b
    ld      (in_n), a
    ret
my_up:
    ld      hl, (cur_wy)
    call    at_most
    ret     z
    ld      e, b
    ld      d, 0
    ld      hl, (cur_wy)
    or      a
    sbc     hl, de
    ld      (cur_wy), hl
    ld      de, (scroll)
    or      a
    sbc     hl, de
    jr      c, my_view          ; (cannot be above it, but do not rely on it)
    ld      a, l
    cp      EDGE
    ret     nc
my_view:
    ex      de, hl
    call    at_most
    ld      a, b
    neg
    ld      (in_n), a
    ret
at_most:                        ; B = min(B, HL). Z if 0.
    ld      a, h
    or      a
    jr      nz, am_ok
    ld      a, l
    cp      b
    jr      nc, am_ok
    ld      b, a
am_ok:
    ld      a, b
    or      a
    ret

; scroll_view: move the view in_n lines down the level (or up), and draw the
; cursor. At most STRIP_H lines at a time.
scroll_view:
    xor     a
    ld      (in_still), a
    ld      a, (panel_off)
    or      a
    call    z, panel_hide
    ld      a, (in_n)
sv_next:
    ld      b, a
    cp      STRIP_H + 1         ; (as unsigned: C if 0 to STRIP_H)
    jr      c, sv_part
    cp      -STRIP_H
    jr      nc, sv_part
    rlca
    ld      a, STRIP_H
    jr      nc, sv_part
    ld      a, -STRIP_H
sv_part:
    ld      (in_n), a
    ld      c, a
    ld      a, b
    sub     c
    push    af                  ; what is left
    call    sv_move
    pop     af
    jr      nz, sv_next
    jp      cur_draw

; sv_move: in_n lines, STRIP_H at most. The new lines are made ready first and
; put where the scroll latch will bring them into view: under the view, or last in
; the panel. So the view never shows a line that is not drawn.
sv_move:
    ld      a, (in_n)           ; scroll += n
    ld      e, a
    rlca
    sbc     a, a
    ld      d, a
    ld      hl, (scroll)
    add     hl, de
    ld      (scroll), hl
    ld      c, e
    ld      a, (cur_v)          ; the picture of the cursor moved along
    cp      CUR_HIDDEN
    jr      z, sv_hidden
    sub     c
    cp      BIAS + VIEW_H
    jr      c, sv_hidden
    ld      a, CUR_HIDDEN       ; ... and out
sv_hidden:
    ld      (cur_v), a
    call    view_shift
    ld      a, (in_n)           ; the lines that come into view
    ld      de, (BIAS + VIEW_H) * 256 + BIAS
    or      a
    jp      m, sv_top
    neg
    add     a, d
    ld      e, a
    jr      sv_make
sv_top:
    neg
    add     a, e
    ld      d, a
sv_make:
    call    make_strip
    ld      a, (in_n)           ; to line 208, or to line 256 + n
    ld      d, VIEW_H / 2       ; (2 lines are 256 bytes, and n is even)
    or      a
    jp      p, sv_show
    ld      d, a
    srl     d
    neg
sv_show:
    rrca
    ld      b, a
    call    show_strip
    ld      a, (in_n)
    jp      scroll_hw

; follow_view: no arrow is down. If the cursor follows a crab that nears the
; view's edge, move the view until the crab is well inside; else the view rests.
follow_view:
    ld      a, (lock)
    or      a
    jr      z, at_rest
    ld      hl, (cur_wy)
    ld      de, (scroll)
    or      a
    sbc     hl, de
    ld      a, (fw_on)
    or      a
    ld      bc, 40 * 256 + 156  ; start outside these lines ...
    jr      z, fv_test
    ld      bc, 80 * 256 + 116  ; ... and go on until inside these
fv_test:
    bit     7, h
    jr      nz, fv_up
    ld      a, h
    or      a
    jr      nz, fv_down
    ld      a, l
    cp      b
    jr      c, fv_up
    ld      a, c
    cp      l
    jr      c, fv_down
fv_stop:
    xor     a
    ld      (fw_on), a
    jr      at_rest
fv_up:
    ex      de, hl              ; HL = scroll: the lines above
    call    fv_lines
    jr      z, fv_stop
    neg
    jr      fv_go
fv_down:
    ld      hl, SCROLL_MAX
    or      a
    sbc     hl, de
    call    fv_lines
    jr      z, fv_stop
fv_go:
    ld      (in_n), a
    ld      a, 1
    ld      (fw_on), a
    jp      scroll_view
fv_lines:                       ; 4 lines, 8 in fast forward, no more than HL
    ld      b, 4
    ld      a, (fast)
    or      a
    jp      z, at_most
    ld      b, 8
    jp      at_most

at_rest:                        ; the view is still: bring the panel back
    ld      a, (panel_off)
    or      a
    ret     z
    ld      hl, in_still
    inc     (hl)
    ld      a, (hl)
    cp      SHOW_AFTER
    ret     c
    jp      panel_all

; --- the other keys ---------------------------------------------------------------
keys:
    ld      hl, skill_keys
    ld      c, 0
ky_skill:
    ld      a, (hl)
    inc     hl
    push    hl
    call    pressed
    pop     hl
    jp      nz, ky_select
    inc     c
    ld      a, c
    cp      8
    jr      c, ky_skill
ky_rest:
    ld      a, KEY_SPACE
    call    pressed
    call    nz, give
    ld      a, KEY_HTAB
    call    pressed
    call    nz, jump
    ld      a, KEY_P
    call    pressed
    jr      z, ky_fast
    ld      hl, paused
    ld      a, (hl)
    xor     1
    ld      (hl), a
    ld      a, 1
    ld      (pn_tempo), a
    ld      (pn_ltempo), a
ky_fast:
    ld      a, KEY_S            ; S twice: every crab bursts
    call    pressed
    jr      z, ky_hurry
    ld      hl, asking
    ld      a, (hl)
    or      a
    ld      (hl), ASK_TIME
    ld      a, 1
    ld      (pn_ask), a
    jr      z, ky_hurry
    ld      (hl), 0
    call    ask_over
    call    pop_all
ky_hurry:                       ; F: while held
    ld      a, KEY_F
    call    is_down
    ld      hl, t_fast
    or      (hl)
    ld      (fast), a
    ld      a, KEY_T            ; show the work per step instead of the state
    call    pressed
    jr      z, ky_ask
    ld      hl, show_ms
    ld      a, (hl)
    xor     1
    ld      (hl), a
    ld      a, 1
    ld      (pn_state), a
ky_ask:
    ld      a, KEY_L            ; sound off and on
    call    pressed
    call    nz, snd_mute
    ld      a, KEY_BRYT
    call    pressed
    ld      a, 1
    jr      nz, ky_request
    ld      a, KEY_R
    call    pressed
    ld      a, 2
    jr      nz, ky_request
    call    help_key
    ld      a, 3
    jr      nz, ky_request
    ld      a, KEY_N            ; not told on any screen
    call    pressed
    jr      z, ky_tempo
    ld      a, 4
ky_request:
    ld      (request), a
ky_tempo:                       ; + and -: every second poll while held. In fast
                                ; forward by 2 every poll, so that the rate keeps up
                                ; with the game, but only after a tap's time
    ld      c, 1
    ld      a, KEY_PLUS
    call    kbd_test
    jr      nz, ky_change
    ld      a, KEY_KP_PLUS
    call    kbd_test
    jr      nz, ky_change
    ld      c, -1
    ld      a, KEY_MINUS
    call    kbd_test
    jr      nz, ky_change
    ld      a, KEY_KP_MINUS
    call    kbd_test
    jr      nz, ky_change
    xor     a
    ld      (in_tempo), a
    ret
ky_change:
    ld      hl, in_tempo
    ld      b, (hl)
    inc     (hl)
    ld      a, b
    cp      TAP
    jr      c, ky_slow
    ld      a, (fast)
    or      a
    jr      z, ky_slow
    call    ky_rate             ; once here and once below: 99 is not passed over
    jr      ky_rate
ky_slow:
    bit     0, b
    ret     nz
ky_rate:                        ; C = 1 / -1. Keeps C.
    ld      a, (rate)
    add     a, c
    ld      b, a
    cp      100
    ret     nc
    ld      a, (lv_rate)
    dec     a
    cp      b
    ret     nc
    ld      a, b
    ld      (rate), a
    ld      a, 1
    ld      (pn_tempo), a
    ret
ky_select:                      ; C = skill
    call    snd_play
    defb    SFX_MOVE
    ld      a, (skill)
    ld      e, a
    ld      d, 0
    ld      hl, pn_buttons      ; both buttons change
    add     hl, de
    ld      (hl), 1
    ld      a, c
    ld      (skill), a
    ld      e, a
    ld      hl, pn_buttons
    add     hl, de
    ld      a, 1
    ld      (hl), a
    ld      (pn_name), a
    jp      ky_rest
ask_over:                       ; take the question away
    ld      a, 1
    ld      (ask_wipe), a
    ld      (pn_ask), a
    ret
skill_keys:
    defb    KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8

; jump: the cursor goes to the next crab for the skill, and follows it.
jump:
    call    next_crab
    ret     z
    inc     a
    ld      (lock), a
    xor     a
    ld      (fw_on), a
    ld      l, (ix + 2)         ; in the view (or nearly)?
    ld      h, (ix + 3)
    ld      de, (scroll)
    or      a
    sbc     hl, de
    jr      c, jp_view
    ld      a, h
    or      a
    jr      nz, jp_view
    ld      a, l
    cp      VIEW_H + CRAB_H - 1
    jp      c, follow_step
jp_view:                        ; no: show the level with it in the middle
    ld      l, (ix + 2)
    ld      h, (ix + 3)
    ld      de, 104
    or      a
    sbc     hl, de
    jr      nc, jp_top
    ld      hl, 0
jp_top:
    res     0, l
    ld      de, SCROLL_MAX
    push    hl
    or      a
    sbc     hl, de
    pop     hl
    jr      c, jp_set
    ex      de, hl
jp_set:
    ld      (scroll), hl
    call    view_again
    ld      a, CUR_HIDDEN       ; the new picture has no cursor until
    ld      (cur_v), a          ; follow_step puts it there
    call    draw_view
    ld      a, 1
    ld      (pn_gauge), a
    jp      follow_step

; pressed: A = key: NZ if it went down since the last poll. Keeps C, DE.
pressed:
    call    kbd_test
    ret     z
    ld      b, a                ; its bit; HL -> its column
    push    de
    ld      de, old_keys - kbd_matrix
    add     hl, de
    pop     de
    ld      a, (hl)
    cpl
    and     b
    ret
keep_keys:
    ld      hl, kbd_matrix
    ld      de, old_keys
    ld      bc, KBD_COLUMNS
    ldir
    ret

; wait_key: on a text screen: A = key_code = 0 for the space bar or RETUR,
; 1 BRYT, 2 left, 3 right, 4 up, 5 down, 7 N (before and after a level only).
wait_key:
    call    kbd_scan
wt_loop:
    ld      a, (where)          ; (not on the title picture)
    cp      6
    call    nz, page_idle       ; what is on the page moves meanwhile
    call    keep_keys
    call    kbd_scan
    ld      a, KEY_L            ; sound off and on
    call    pressed
    call    nz, snd_mute
    ld      hl, wait_keys
    ld      c, 0
wt_key:
    ld      a, (hl)
    inc     hl
    push    hl
    call    pressed
    pop     hl
    jr      nz, wt_found
    inc     c
    ld      a, c
    cp      7
    jr      c, wt_key
    ld      a, (where)          ; N: only before and after a level
    and     $FF - 2
    jr      nz, wt_loop
    ld      a, KEY_N
    call    pressed
    jr      z, wt_loop
wt_found:
    ld      a, c
    cp      6                   ; RETUR
    jr      nz, wt_code
    xor     a
wt_code:
    ld      (key_code), a
    push    af
    and     7 - 1               ; (0, 1: choose; the arrows: move)
    jr      z, wt_choose
    cp      6
    jr      z, wt_choose
    call    snd_play
    defb    SFX_MOVE
    jr      wt_heard
wt_choose:
    call    snd_play
    defb    SFX_CHOOSE
wt_heard:
    pop     af
    or      a
    ret
wait_keys:
    defb    KEY_SPACE, KEY_BRYT, KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_RETUR

help_key:                       ; NZ: H or HJELP went down
    ld      a, KEY_H
    call    pressed
    ret     nz
    ld      a, KEY_HJELP
    jp      pressed

; wait_help: until H, HJELP, the space bar or BRYT; then play can go on.
wait_help:
    call    page_idle
    call    keep_keys
    call    kbd_scan
    call    help_key
    jr      nz, wh_done
    ld      a, KEY_SPACE
    call    pressed
    jr      nz, wh_done
    ld      a, KEY_BRYT
    call    pressed
    jr      z, wait_help
wh_done:
    call    keep_keys           ; the key that closed it does nothing more
    ld      a, (tick_count)
    ld      (in_due), a
    ret

    SECTION bss
request:    defs 1              ; 1: quit, 2: start the level again, 3: help, 4: the next level
in_due:     defs 1
in_held:    defs 1
in_still:   defs 1
in_n:       defs 1
in_busy:    defs 1
paused:     defs 1
asking:     defs 1              ; polls left to press S again, 0 = not asked
fast:       defs 1              ; fast forward
fw_on:      defs 1              ; the view is following a crab
in_tempo:   defs 1
old_keys:   defs KBD_COLUMNS
