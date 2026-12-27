; KRABBEGANG - plat/timer.asm: the game's tick, 62.5 Hz, from the firmware's CTC 3
; interrupt by chaining onto its IM 2 vector. It also drives the sounds and the music.
;
; The interrupt comes 125 times a second on a TIKI-100, where the CTC has the CPU's
; 4 MHz, but 62.5 times in MAME, which gives it 2 MHz. So it is timed against the CPU
; at the start, and if it is the fast one, every second interrupt is a tick.
    INCLUDE "tiki.inc"
    PUBLIC  timer_init, timer_shutdown, tick_count
    EXTERN  snd_on, snd_tick, mus_on, mus_tick
TIMED       equ 4               ; interrupts

    SECTION code_low
timer_init:
    di
    ld      hl, (VEC_CTC3)
    ld      (tick_chain + 1), hl
    ld      hl, tick_isr
    ld      (VEC_CTC3), hl
    ei
    ld      hl, tick_count      ; from one interrupt ...
    ld      a, (hl)
tm_edge:
    cp      (hl)
    jr      z, tm_edge
    add     a, 1 + TIMED        ; ... until so many more
    ld      bc, 0
tm_loop:                        ; 25 cycles: 5120 times at 125 Hz, 10240 at 62.5,
    inc     bc                  ; less what the interrupts and wait states take
    cp      (hl)
    jr      nz, tm_loop
    ld      a, b
    cp      7168 / 256
    ret     nc
    ld      a, 1
    ld      (tick_half + 1), a
    ret
timer_shutdown:
    di
    ld      hl, (tick_chain + 1)
    ld      (VEC_CTC3), hl
    ei
    ret
    SECTION code_high
tick_isr:
    push    af
    ld      a, (tick_turn)
tick_half:
    xor     0                   ; (1: only every second time)
    ld      (tick_turn), a
    jr      nz, tick_other
    push    hl
    ld      hl, (tick_count)
    inc     hl
    ld      (tick_count), hl
    ld      a, (snd_on)
    or      a
    call    nz, snd_tick
    ld      a, (mus_on)
    or      a
    call    nz, mus_tick
    pop     hl
tick_other:
    pop     af
tick_chain:
    jp      0
    SECTION bss
tick_count: defs 2
tick_turn:  defs 1
