; KRABBEGANG - plat/sound.asm: sound effects on AY channels A and B.
;
; The game only notes what to play; the system tick does all writing to the AY.
; Two rules, or the picture breaks: never write register 14 (the scroll latch),
; and keep bit 6 of register 7 set. Channel C is the music's (music.asm).
    INCLUDE "tiki.inc"
    INCLUDE "../build/data/sound.inc"
    PUBLIC  snd_play, snd_quiet, snd_finish, snd_mute, snd_tick, snd_on, snd_chan, sfx_tab, muted
    PUBLIC  sk_mixer, sk_write
    EXTERN  tick_count, mus_on, music_stop, music_sync

AY_NOISE    equ 6
AY_MIXER    equ 7
AY_VOL_A    equ 8
MIXER_OFF   equ $7F
FINISH      equ 6               ; ticks a sound may go on before the disk is read

; a channel (snd_chan):
CH_PRI      equ 0               ; priority, 0 = silent
CH_MARK     equ 1               ; the effect's number + 1, 0 = silent
CH_NEXT     equ 2               ; its next step: ticks (0 = the end), noise pitch
                                ;  + 128 tone + 64 noise, period (2), slide a tick,
                                ;  volume x 16, fade a tick
CH_LEFT     equ 4               ; ticks left of this step
CH_PERIOD   equ 5
CH_SLIDE    equ 7
CH_VOL      equ 8
CH_FADE     equ 9
CH_SIZE     equ 10

    SECTION code_low
; snd_play: call snd_play, then DEFB the effect's number. Keeps every register
; and flag. An effect that sounds already begins again; otherwise it takes a
; silent channel, or the one with the lowest priority unless that is higher.
snd_play:
    ex      (sp), hl
    push    af
    ld      a, (hl)
    inc     hl
    push    hl
    push    bc
    push    de
    ld      c, a
    ld      a, (muted)
    or      a
    jr      nz, sp_done
    ld      b, a
    ld      l, c
    ld      h, a
    add     hl, hl
    add     hl, bc
    ld      de, sfx_tab
    add     hl, de
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    ld      b, (hl)             ; B = priority, DE = the first step
    inc     c
    ld      hl, snd_chan + CH_MARK
    ld      a, (hl)
    dec     hl
    cp      c
    jr      z, sp_take
    ld      a, (snd_chan + CH_SIZE + CH_MARK)
    cp      c
    jr      z, sp_b
    ld      a, (snd_chan + CH_SIZE + CH_PRI)
    cp      (hl)
    jr      nc, sp_this
sp_b:
    ld      hl, snd_chan + CH_SIZE
sp_this:
    ld      a, b
    cp      (hl)
    jr      c, sp_done
sp_take:
    di
    ld      (hl), b
    inc     hl
    ld      (hl), c
    inc     hl
    ld      (hl), e
    inc     hl
    ld      (hl), d
    inc     hl
    ld      a, 1                ; from the next tick on
    ld      (hl), a
    ld      (snd_on), a
    ei
sp_done:
    pop     de
    pop     bc
    pop     hl
    pop     af
    ex      (sp), hl
    ret

; snd_finish: before the disk is used, when the tick may stand still and a tone
; would hang: let a short sound end, but cut a long one. Keeps BC, DE, HL.
snd_finish:
    push    bc
    push    hl
    ld      a, (mus_on)
    or      a
    call    nz, music_stop
    pop     hl
    ld      a, (tick_count)
    add     a, FINISH
    ld      c, a
sf_wait:
    ld      a, (snd_on)
    or      a
    jr      z, sf_silent
    ld      a, (tick_count)
    sub     c
    jp      m, sf_wait
    call    snd_quiet
sf_silent:
    pop     bc
    ret

; snd_quiet: silence, now. Keeps BC, DE, HL.
snd_quiet:
    push    hl
    push    bc
    di
    ld      hl, snd_chan
    ld      b, 2 * CH_SIZE
    xor     a
    ld      (snd_on), a
sq_clear:
    ld      (hl), a
    inc     hl
    djnz    sq_clear
    ld      a, AY_VOL_A
    out     (PORT_PSG_REG), a
    xor     a
    out     (PORT_PSG_DATA), a
    ld      a, AY_VOL_A + 1
    out     (PORT_PSG_REG), a
    xor     a
    out     (PORT_PSG_DATA), a
    ld      a, AY_MIXER
    out     (PORT_PSG_REG), a
    ld      a, MIXER_OFF
    ld      (mixer), a
    out     (PORT_PSG_DATA), a
    ei
    pop     bc
    pop     hl
    ret

; snd_mute: sound off, or on again.
snd_mute:
    ld      a, (muted)
    xor     1
    ld      (muted), a
    push    af
    call    nz, snd_quiet
    call    music_sync
    pop     af
    ret     nz
    call    snd_play
    defb    SFX_CHOOSE
    ret

    SECTION code_high
; snd_tick: from the tick's interrupt, while snd_on. Destroys AF and HL.
snd_tick:
    push    bc
    push    de
    push    ix
    xor     a
    ld      (snd_on), a
    ld      ix, snd_chan
    ld      c, a                ; C = 0: channel A, 1: B
    call    sk_channel
    ld      ix, snd_chan + CH_SIZE
    ld      c, 1
    call    sk_channel
    pop     ix
    pop     de
    pop     bc
    ret
sk_channel:
    ld      a, (ix + CH_MARK)
    or      a
    ret     z
    ld      (snd_on), a
    dec     (ix + CH_LEFT)
    jr      z, sk_next
    ld      e, (ix + CH_SLIDE)
    ld      a, e
    rlca
    sbc     a, a
    ld      d, a
    ld      l, (ix + CH_PERIOD)
    ld      h, (ix + CH_PERIOD + 1)
    add     hl, de
    ld      (ix + CH_PERIOD), l
    ld      (ix + CH_PERIOD + 1), h
    ld      a, (ix + CH_VOL)
    sub     (ix + CH_FADE)
    jr      nc, sk_volume
    xor     a
sk_volume:
    ld      (ix + CH_VOL), a
sk_write:                       ; HL = period, A = volume x 16
    rrca
    rrca
    rrca
    rrca
    and     $0F
    ld      b, a
    ld      a, c
    add     a, a
    out     (PORT_PSG_REG), a
    ld      a, l
    out     (PORT_PSG_DATA), a
    ld      a, c
    add     a, a
    inc     a
    out     (PORT_PSG_REG), a
    ld      a, h
    out     (PORT_PSG_DATA), a
    ld      a, c
    add     a, AY_VOL_A
    out     (PORT_PSG_REG), a
    ld      a, b
    out     (PORT_PSG_DATA), a
    ret
sk_next:                        ; the next step
    ld      l, (ix + CH_NEXT)
    ld      h, (ix + CH_NEXT + 1)
    ld      a, (hl)
    inc     hl
    or      a
    jr      z, sk_end
    ld      (ix + CH_LEFT), a
    ld      b, (hl)
    inc     hl
    call    sk_mixer
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    ld      (ix + CH_PERIOD), e
    ld      (ix + CH_PERIOD + 1), d
    ld      a, (hl)
    inc     hl
    ld      (ix + CH_SLIDE), a
    ld      b, (hl)
    inc     hl
    ld      a, (hl)
    inc     hl
    ld      (ix + CH_FADE), a
    ld      (ix + CH_NEXT), l
    ld      (ix + CH_NEXT + 1), h
    ex      de, hl
    ld      a, b
    jr      sk_volume
sk_end:
    ld      (ix + CH_PRI), a
    ld      (ix + CH_MARK), a
    ld      b, a
    call    sk_mixer
    ld      hl, 0
    xor     a
    jr      sk_write
sk_mixer:                       ; B = noise pitch + 128 tone + 64 noise
    ld      de, $F609           ; keep the other channels' bits; both of its own off
    bit     7, b
    jr      z, sm_noise
    res     0, e
sm_noise:
    bit     6, b
    jr      z, sm_shift
    res     3, e
    ld      a, AY_NOISE
    out     (PORT_PSG_REG), a
    ld      a, b
    and     $1F
    out     (PORT_PSG_DATA), a
sm_shift:
    ld      b, c                ; channel A, B or C
    inc     b
    jr      sm_test
sm_channel:
    rlc     d
    rlc     e
sm_test:
    djnz    sm_channel
    ld      a, AY_MIXER
    out     (PORT_PSG_REG), a
    ld      a, (mixer)
    and     d
    or      e
    ld      (mixer), a
    out     (PORT_PSG_DATA), a
    ret

    INCLUDE "../build/data/sounddat.inc"

    SECTION bss
snd_on:     defs 1              ; is there anything to do?
muted:      defs 1
mixer:      defs 1              ; what register 7 holds
snd_chan:   defs 2 * CH_SIZE
