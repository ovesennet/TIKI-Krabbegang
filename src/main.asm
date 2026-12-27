; KRABBEGANG - main.asm: start, the level loop, timing, test hooks.
;
; Tests drive it through the t_ variables (tests\core\run.py).
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    INCLUDE "plat/keys.inc"
    PUBLIC  steps, font, sprite_tab, fuse_digits, looks, more
    PUBLIC  t_cmd, t_free, t_stop, t_halted, work_ticks, t_table
    EXTERN  vid_init, vid_shutdown
    EXTERN  timer_init, timer_shutdown, tick_count
    EXTERN  kbd_flush, poll, input_init, wait_key, wait_help, request
    EXTERN  gfx_init, prep_view, draw_crabs, draw_view, scroll
    EXTERN  crabs, crabs_step, crabs_place
    EXTERN  skills, lv_hatch_y, level_init, hatch_step, clock_step, level_over, percent, lv_save
    EXTERN  levels_count, level_head, level_body, level_no, n_levels, map_of
    EXTERN  dos_init, dos_shutdown, dos_reset, save_load, save_result, sv_opened
    EXTERN  menu_main, menu_levels, menu_howto, disk_error, screen_reading, where
    EXTERN  trap_step, draw_changes, title_show, title_wait, music_stop, set_look, glow_step
    EXTERN  skill, give_to, target_step, cur_wx, cur_wy, cur_x, cur_v, cur_col
    EXTERN  follow_step, paused, fast, tab_at
    EXTERN  panel_plain, panel_all, panel_work, panel_time, pn_tid
    EXTERN  screen_before, screen_after, screen_help, page
    EXTERN  snd_play, snd_quiet

PH_BEFORE   equ 0               ; phase, for the tests
PH_PLAY     equ 1
PH_AFTER    equ 2

    ; section order and addresses
    SECTION code_low
    ORG     $0100
    SECTION data_low
    SECTION payload
    SECTION code_high
    ORG     KERNEL
    SECTION bss_crabs
    ORG     BSS
    SECTION bss_view            ; $C200, page aligned: crabs are 512 bytes
    SECTION bss

    SECTION code_low
start:
    ld      sp, STACK_TOP
    ld      hl, files           ; the high parts follow the low part in the file
    ld      de, KERNEL
    ld      bc, STAGE - KERNEL
    ldir
    ld      de, SPRITES
    ld      bc, MAP - SPRITES
    ldir
    ld      hl, BSS
    ld      de, BSS + 1
    ld      bc, $07FF
    ld      (hl), 0
    ldir
    call    snd_quiet
    call    timer_init
    call    vid_init
    call    gfx_init
    call    dos_init
    ld      a, SK_DIG
    ld      (skill), a
    call    title_show
st_count:
    call    levels_count
    jr      nc, st_save
    call    trouble
    jr      st_count
st_save:
    call    save_load
    jr      nc, st_level
    call    trouble
    jr      st_save
st_level:
    ld      a, (sv_opened)      ; begin with the newest level
    ld      hl, n_levels
    cp      (hl)
    jr      c, st_newest
    ld      a, (hl)
st_newest:
    dec     a
    ld      (level_no), a
    call    title_wait

menu_loop:
    xor     a
    ld      (phase), a
    call    menu_main
    or      a
    jr      z, level_loop
    dec     a
    jr      z, mu_levels
    dec     a
    jp      nz, quit
    call    menu_howto
    jr      menu_loop
mu_levels:
    call    menu_levels
    or      a
    jr      nz, menu_loop

level_loop:
    call    music_stop
    xor     a
    ld      (phase), a
    ld      (where), a
    call    level_head
    jr      nc, ll_show
    call    trouble
    jr      level_loop
ll_show:
    call    screen_before
    ld      a, 2
    ld      (where), a
ll_key:
    call    wait_key
    or      a
    jr      z, ll_read
    cp      7
    jr      z, next_level
    dec     a
    jr      z, menu_loop
    ld      hl, level_no        ; left or right: another open level
    dec     a
    jr      z, ll_left
    dec     a
    jr      nz, ll_key
    ld      a, (hl)
    inc     a
    ld      hl, sv_opened
    cp      (hl)
    jr      nc, ll_key
    ld      hl, n_levels
    cp      (hl)
    jr      nc, ll_key
    ld      (level_no), a
    jr      level_loop
ll_left:
    ld      a, (hl)
    or      a
    jr      z, ll_key
    dec     (hl)
    jr      level_loop
next_level:                     ; N: start the next level, open or not, won or not
    xor     a
    ld      (phase), a
    ld      (where), a
    ld      a, (level_no)
    inc     a
    ld      hl, n_levels
    cp      (hl)
    jr      c, nl_this
    xor     a                   ; after the last: the first
nl_this:
    ld      (level_no), a
    ld      a, STARS_FEW
    call    page                ; the old level, or its numbers, away
nl_head:
    call    level_head
    jr      nc, ll_read
    call    trouble
    jr      nl_head
ll_read:
    xor     a
    ld      (where), a
    call    screen_reading
    call    level_body
    jr      nc, ll_play
    call    trouble
    jr      ll_read
ll_play:
    call    set_look
    jr      play

; trouble: say that a file cannot be read. Returns to try again.
trouble:
    call    disk_error
    or      a
    jp      nz, quit
    jp      dos_reset
play:
    call    level_init
    call    pick_skill
    ld      hl, (lv_hatch_y)    ; the view begins where the crabs come out
    ld      de, -104
    add     hl, de
    jr      c, py_low
    ld      hl, 0
py_low:
    res     0, l
    ld      de, 512 - VIEW_H
    push    hl
    or      a
    sbc     hl, de
    pop     hl
    jr      c, py_scroll
    ex      de, hl
py_scroll:
    ld      (scroll), hl
    ld      de, 96              ; the cursor starts in the middle
    add     hl, de
    ld      (cur_wy), hl
    ld      hl, 0
    ld      (steps), hl
    ld      (work_ticks), hl
    ld      hl, t_script
    ld      (t_at), hl
    ld      a, NCRAB - 1        ; TAB begins with the first crab
    ld      (tab_at), a
    ld      a, 60
    ld      (cur_wx), a
    ld      (cur_x), a
    ld      a, 96 + BIAS
    ld      (cur_v), a
    ld      a, $22
    ld      (cur_col), a
    call    prep_view
    call    draw_view
    call    panel_plain
    call    panel_all
    call    input_init
    ld      hl, (tick_count)
    ld      (step_due), hl
    ld      a, PH_PLAY
    ld      (phase), a
    call    snd_play
    defb    SFX_HATCH

main_loop:
    ld      hl, (tick_count)
    ld      (step_from), hl
    call    one_step
    ld      a, (fast)           ; fast forward: draw every second step
    or      a
    jr      z, ml_draw
    ld      a, (steps)          ; (the even ones)
    rrca
    call    c, one_step
ml_draw:
    call    prep_view
    call    follow_step
    call    poll                ; (never between crabs_step and prep_view)
    call    draw_crabs          ; polls the keys too, between boxes
    call    draw_changes
    call    glow_step
    call    target_step
    call    count_time
    call    stop_test
    call    pace
ml_pause:
    call    pause
    ld      a, (request)
    dec     a
    jp      z, menu_loop
    dec     a
    jp      z, play             ; again
    dec     a
    jr      z, ml_help
    dec     a
    jp      z, next_level
    jr      ml_over
ml_help:
    ld      (request), a        ; help: the game stands still meanwhile
    call    screen_help
    call    wait_help
    call    draw_view
    call    panel_plain
    call    panel_all
    ld      hl, (tick_count)
    ld      (step_due), hl
    jr      ml_pause            ; (it may have been paused already)
ml_over:
    ld      a, (t_free)
    and     2
    jp      nz, main_loop
    call    level_over
    jp      nz, main_loop

    ; --- the result ---
    call    percent
    ld      hl, lv_save
    cp      (hl)
    ld      a, 0
    jr      c, ml_lost
    inc     a
ml_lost:
    ld      (won), a
    ld      c, a                ; is there a next level?
    ld      a, (level_no)
    inc     a
    ld      hl, n_levels
    cp      (hl)
    ld      a, 0
    adc     a, a
    and     c
    ld      (more), a
    ld      a, (won)
    or      a
    call    nz, save_result
    ld      a, PH_AFTER
    ld      (phase), a
    call    screen_after
    ld      a, (won)
    or      a
    jr      z, ml_sad
    call    snd_play
    defb    SFX_WON
    call    snd_play
    defb    SFX_WON2
    jr      ml_after
ml_sad:
    call    snd_play
    defb    SFX_LOST
    call    snd_play
    defb    SFX_LOST2
ml_after:
    call    wait_key
    cp      7
    jp      z, next_level
    dec     a
    jp      z, menu_loop
    inc     a
    jr      nz, ml_after
    ld      a, (more)
    ld      hl, level_no
    add     a, (hl)
    ld      (hl), a
    jp      level_loop

quit:
    call    music_stop
    call    snd_quiet
    call    dos_shutdown
    call    vid_shutdown
    call    timer_shutdown
    call    kbd_flush
    jp      0

; pick_skill: a level begins with a skill it has: the one from last time, or
; else its last: not Smelle, if there is another. (With none at all, nothing changes.)
pick_skill:
    ld      a, (skill)
    ld      e, a
    ld      d, 0
    ld      hl, skills
    add     hl, de
    ld      a, (hl)
    or      a
    ret     nz
    ld      hl, skills + 7
    ld      bc, 8 * 256 + 7
ps_next:
    ld      a, (hl)
    or      a
    jr      nz, ps_this
    dec     hl
    dec     c
    djnz    ps_next
    ret
ps_this:
    ld      a, c
    ld      (skill), a
    ret

; one_step: everything that moves, one step on, without drawing.
one_step:
    call    commands
    ld      a, (t_free)
    and     2
    jr      nz, os_crabs
    call    hatch_step
    or      a
    call    clock_step
    jr      nc, os_crabs
    ld      a, 1
    ld      (pn_tid), a
os_crabs:
    call    trap_step
    call    crabs_step
    ld      hl, (steps)
    inc     hl
    ld      (steps), hl
    ret

; pause: wait here while the game is paused. The keys, the cursor and the
; panel go on.
pause:
    ld      a, (paused)
    or      a
    ret     z
pu_loop:
    call    poll
    call    panel_work
    call    target_step
    ld      a, (request)
    or      a
    ret     nz
    ld      a, (paused)
    or      a
    jr      nz, pu_loop
    ld      hl, (tick_count)
    ld      (step_due), hl
    ret

; --- timing ----------------------------------------------------------------------
count_time:                     ; add this step's work; every 8 steps show it
    ld      hl, (tick_count)
    ld      de, (step_from)
    or      a
    sbc     hl, de
    ld      de, (work_ticks)
    add     hl, de
    ld      (work_ticks), hl
    ld      a, (t_free)
    rrca
    ret     c
    ld      a, (steps)
    and     7
    ret     nz
    ld      a, l                ; 8 steps' ticks x 16 ms / 8 = x 2
    add     a, a
    ld      hl, 0
    ld      (work_ticks), hl
    jp      panel_time
pace:                           ; wait until the step is due
    ld      a, (t_free)
    rrca
    ret     c
    ld      a, (fast)
    or      a
    jr      z, pc_normal
    ld      hl, (tick_count)    ; fast forward: 4 ticks at least, never late
    ld      de, (step_from)
    or      a
    sbc     hl, de
    ld      a, l
    ld      hl, (tick_count)
    ld      (step_due), hl
    cp      4
    ret     nc
    call    poll
    call    panel_work
    jr      pace
pc_normal:
    ld      hl, (step_due)
    ld      de, STEP_TICKS
    add     hl, de
    ld      (step_due), hl
pc_wait:
    call    poll
    call    panel_work
    ld      de, (tick_count)
    ld      hl, (step_due)
    or      a
    sbc     hl, de
    ret     z
    jp      p, pc_wait
    ld      a, l                ; a tick or two over (a scroll step): keep time
    cp      -3
    ret     nc
    ld      (step_due), de      ; late: do not try to catch up
    ld      hl, late
    inc     (hl)
    ret

; --- test hooks --------------------------------------------------------------------
commands:                       ; t_cmd = 1: place all crabs from t_table
    call    script
    ld      a, (t_cmd)
    or      a
    ret     z
    ld      hl, t_table
    call    crabs_place
    call    prep_view
    call    draw_view
    xor     a
    ld      (t_cmd), a
    ld      hl, t_script
    ld      (t_at), hl
    ld      hl, 0
    ld      (steps), hl
    ld      (work_ticks), hl
    ld      hl, (tick_count)
    ld      (step_from), hl
    ret
script:                         ; a recorded solution: give skills at their steps
    ld      hl, (t_at)
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    ld      a, d
    or      e
    ret     z
    inc     hl
    push    hl
    ld      hl, (steps)
    or      a
    sbc     hl, de
    pop     hl
    ret     nz
    ld      a, (hl)             ; crab * 16
    inc     hl
    add     a, a
    add     a, a
    add     a, a
    ld      e, a
    ld      d, 0
    ld      ix, crabs
    add     ix, de
    add     ix, de
    ld      a, (hl)
    inc     hl
    ld      (t_at), hl
    ld      hl, skill
    ld      b, (hl)
    ld      (hl), a
    push    bc
    call    give_to
    pop     bc
    ld      a, b
    ld      (skill), a
    ld      a, 0
    adc     a, 0
    ld      hl, t_refused
    add     a, (hl)
    ld      (hl), a
    jr      script              ; more in the same step?
stop_test:                      ; halt after step t_stop until released
    ld      hl, (t_stop)
    ld      a, h
    or      l
    ret     z
    ld      de, (steps)
    sbc     hl, de
    ret     nz
    ld      a, $A5
    ld      (t_halted), a
st_wait:
    ld      a, (t_halted)
    or      a
    jr      nz, st_wait
    ld      hl, (tick_count)
    ld      (step_due), hl
    ret

    SECTION data_low
font:
    BINARY  "../build/data/font.bin"
icons:
    BINARY  "../build/data/icons.bin"
    INCLUDE "../build/data/tables.inc"
    PUBLIC  icons
    SECTION payload
files:                          ; build.ps1 appends the high parts here

    SECTION bss
steps:      defs 2
step_from:  defs 2
step_due:   defs 2
work_ticks: defs 2
late:       defs 1
phase:      defs 1
won:        defs 1
more:       defs 1              ; 1: won, and there is a next level
t_cmd:      defs 1
t_free:     defs 1              ; bit 0: no pacing; bit 1: no hatch, clock or end
t_stop:     defs 2
t_halted:   defs 1
t_fast:     defs 1              ; 1: as if F were held
t_scroll:   defs 1              ; 1 / -1: as if an arrow were held
t_script:   defs 24 * 4         ; step (2), crab, skill; ends with step 0
t_at:       defs 2
t_refused:  defs 1              ; skills the rules did not allow
    PUBLIC  t_refused
t_table:    defs NCRAB * 4
    PUBLIC  t_scroll, t_fast, t_script, late, phase, won
