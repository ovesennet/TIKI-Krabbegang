; KRABBEGANG - plat/music.asm: the menus' tune on the AY's three channels.
;
; MUSIKK.DAT (tools\make-music.py, which describes it) is read to where the ground
; is while a level is played, and has the player's variables, too. An effect on
; channel A or B takes it from the tune for as long as it lasts.
    INCLUDE "tiki.inc"
    PUBLIC  mus_tick, mus_on, music_go, music_stop, music_sync, song_in
    EXTERN  sk_mixer, sk_write, snd_chan, muted
    EXTERN  file_open, file_size, read_records

M_LEFT      equ MASK            ; ticks left of the row
M_SPEED     equ MASK + 1
M_CHANS     equ MASK + 2        ; three of these:
MC_ORDER    equ 0
MC_PATTERN  equ 2
MC_LEFT     equ 4               ; rows
MC_ROWS     equ 5
MC_INST     equ 6
MC_AT       equ 8               ; place in the instrument
MC_NOTE     equ 10
MC_SIZE     equ 12
M_INSTS     equ MASK + 38
M_PERIODS   equ MASK + 102
CH_MARK     equ 1               ; in sound.asm's channels
CH_SIZE     equ 10
AY_VOL_A    equ 8
TONE        equ 16

    SECTION code_high
; mus_tick: from the tick's interrupt, after the effects, while mus_on.
; Destroys AF and HL.
mus_tick:
    push    bc
    push    de
    push    ix
    ld      hl, M_LEFT
    dec     (hl)
    jr      nz, mt_sound
    ld      a, (M_SPEED)
    ld      (hl), a
    ld      ix, M_CHANS
    ld      b, 3
mt_rows:
    push    bc
    dec     (ix + MC_LEFT)
    call    z, mt_row
    ld      de, MC_SIZE
    add     ix, de
    pop     bc
    djnz    mt_rows
mt_sound:
    ld      ix, M_CHANS
    ld      c, 0
mt_channel:
    push    bc
    call    mt_inst
    pop     bc
    ld      de, MC_SIZE
    add     ix, de
    inc     c
    ld      a, c
    cp      3
    jr      c, mt_channel
    pop     ix
    pop     de
    pop     bc
    ret

mt_row:                         ; the pattern goes on until something lasts
    ld      l, (ix + MC_PATTERN)
    ld      h, (ix + MC_PATTERN + 1)
mr_next:
    ld      a, (hl)
    inc     hl
    cp      96
    jr      c, mr_note
    sub     128
    jr      c, mr_length
    cp      64
    jr      c, mr_instrument
    cp      254 - 128
    jr      c, mr_hold          ; 253
    jr      z, mr_rest
    ld      l, (ix + MC_ORDER)  ; 255: the next pattern
    ld      h, (ix + MC_ORDER + 1)
mr_order:
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    ld      a, d
    or      e
    jr      nz, mr_pattern
    ld      a, (hl)
    inc     hl
    ld      h, (hl)
    ld      l, a
    jr      mr_order
mr_pattern:
    ld      (ix + MC_ORDER), l
    ld      (ix + MC_ORDER + 1), h
    ex      de, hl
    jr      mr_next
mr_length:
    add     a, 128 - 95
    ld      (ix + MC_ROWS), a
    jr      mr_next
mr_instrument:
    push    hl
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, M_INSTS
    add     hl, de
    ld      a, (hl)
    inc     hl
    ld      h, (hl)
    ld      (ix + MC_INST), a
    ld      (ix + MC_INST + 1), h
    pop     hl
    jr      mr_next
mr_note:
    ld      (ix + MC_NOTE), a
    ld      a, (ix + MC_INST)
    ld      (ix + MC_AT), a
    ld      a, (ix + MC_INST + 1)
    jr      mr_begin
mr_rest:
    ld      a, mt_silent & $FF
    ld      (ix + MC_AT), a
    ld      a, mt_silent / 256
mr_begin:
    ld      (ix + MC_AT + 1), a
mr_hold:
    ld      (ix + MC_PATTERN), l
    ld      (ix + MC_PATTERN + 1), h
    ld      a, (ix + MC_ROWS)
    ld      (ix + MC_LEFT), a
    ret
mt_silent:
    defb    0

; mt_inst: a tick of an instrument on channel C.
mt_inst:
    ld      l, (ix + MC_AT)
    ld      h, (ix + MC_AT + 1)
    ld      a, (hl)
    cp      15                  ; go back
    jr      nz, mi_step
    inc     hl
    ld      e, (hl)
    dec     hl
    ld      d, 0
    or      a
    sbc     hl, de
    ld      a, (hl)
mi_step:
    ld      b, a
    or      a
    jr      z, mi_write         ; silent (HL: any period)
    inc     hl
    ld      a, (ix + MC_NOTE)
    bit     7, b
    jr      z, mi_period
    add     a, (hl)
    inc     hl
mi_period:
    push    hl
    ld      l, a
    ld      h, 0
    add     hl, hl
    ld      de, M_PERIODS
    add     hl, de
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    pop     hl
    bit     6, b
    jr      z, mi_noise
    ld      a, (hl)
    inc     hl
    push    hl
    ld      l, a
    rlca
    sbc     a, a
    ld      h, a
    add     hl, de
    ex      de, hl
    pop     hl
mi_noise:
    push    de                  ; flags as the effects have them: 128 tone, 64
    ld      a, b                ; noise, and its pitch
    and     TONE
    rlca
    rlca
    rlca
    ld      e, a
    bit     5, b
    jr      z, mi_flags
    ld      a, (hl)
    inc     hl
    or      $40
    or      e
    ld      e, a
mi_flags:
    ld      (ix + MC_AT), l
    ld      (ix + MC_AT + 1), h
    ld      a, b
    ld      b, e
    pop     hl                  ; the period
    jr      mi_out
mi_write:
    xor     a
    ld      b, a
mi_out:                         ; A = volume in its low half, B = flags, HL = period
    ld      d, a
    ld      a, c                ; does an effect have the channel?
    cp      1
    ld      a, (snd_chan + CH_MARK)
    jr      c, mi_effect
    ld      a, (snd_chan + CH_SIZE + CH_MARK)
    jr      z, mi_effect
    xor     a
mi_effect:
    or      a
    ret     nz
    push    de
    call    sk_mixer
    pop     af
    rlca
    rlca
    rlca
    rlca
    and     $F0
    jp      sk_write

    SECTION code_low
; music_go: play, from where it stopped, or from the start if it has to be read.
; Without the file it is quiet, and it is not looked for again until a level has
; been played.
music_go:
    ld      a, (song_in)
    dec     a
    jr      z, mg_play
    ret     p                   ; 2: there is none
    ld      a, 2
    ld      (song_in), a
    ld      hl, name_music
    call    file_open
    ret     c
    call    file_size
    ret     c
    ld      a, l
    dec     a
    or      h
    ret     m                   ; empty, or more than fits
    ld      b, l
    ld      hl, 0
    ld      de, MASK
    call    read_records
    ret     c
    ld      a, 1
    ld      (song_in), a
mg_play:
    ld      a, 1
    jr      ms_set
; music_stop: before the disk is used and before a level. Keeps DE.
music_stop:
    xor     a
ms_set:
    ld      (mus_ok), a
music_sync:                     ; ... and after L
    ld      a, (muted)
    xor     1
    ld      hl, mus_ok
    and     (hl)
    ld      (mus_on), a
    ret     nz
    ld      a, AY_VOL_A + 2     ; silence, but let effects end
    call    ms_off
    ld      a, (snd_chan + CH_SIZE + CH_MARK)
    or      a
    ld      a, AY_VOL_A + 1
    call    z, ms_off
    ld      a, (snd_chan + CH_MARK)
    or      a
    ret     nz
    ld      a, AY_VOL_A
ms_off:
    di
    out     (PORT_PSG_REG), a
    xor     a
    out     (PORT_PSG_DATA), a
    ei
    ret
name_music:
    defm    "MUSIKK  DAT"

    SECTION bss
mus_on:     defs 1              ; for the tick
mus_ok:     defs 1              ; ... if L has not turned the sound off
song_in:    defs 1              ; 0: not in memory, 1: it is, 2: there is no file
