; KRABBEGANG - gfx/title.asm: the title picture, unpacking, and the colours that
; belong to a tile set.
    INCLUDE "tiki.inc"
    PUBLIC  title_show, title_wait, title_up, unpack, set_look, glow_step, glow_now
    EXTERN  vram_on, vram_off, pal_write, steps, looks
    EXTERN  file_open, file_size, read_records, wait_key, where, lv_tiles, music_go

PART        equ 16              ; records in a part of the picture
LOOK_SIZE   equ 7
SPLASH      equ SPRITES + FR_DROWN / 6 * 256 + FR_DROWN % 6 * 40

    SECTION code_high
; unpack: from HL (above $8000) to video address DE, which goes on. The packing
; is described in tools\make-title.py.
unpack:                         ; (the tick may come between two pieces)
    ld      a, (hl)
    inc     hl
    or      a
    ret     z
    ld      c, a
    di
    call    vram_on
    ld      a, c
    ld      b, 0
    or      a
    jp      m, un_copy
    ldir
un_next:
    call    vram_off
    ei
    jr      unpack
un_copy:
    sub     125                 ; (no carry)
    ld      c, (hl)
    inc     hl
    ld      b, (hl)
    inc     hl
    push    hl
    ld      h, d
    ld      l, e
    sbc     hl, bc
    ld      c, a
    ld      b, 0
    ldir
    pop     hl
    jr      un_next

    SECTION code_low
; title_show: read the picture a part at a time and draw it: title_up = 1. Space
; cuts it short. Without the file there is no picture, and no complaint.
title_show:
    ld      hl, name_title
    call    file_open
    ret     c
    call    file_size
    ret     c
    ld      b, 0                ; parts
    ld      de, PART
    or      a
ti_parts:
    sbc     hl, de
    jr      c, ti_read
    inc     b
    jr      ti_parts
ti_read:
    ld      a, b
    or      a
    ret     z
    ld      hl, 0
    ld      d, h
    ld      e, l
ti_loop:
    push    bc
    push    de
    ld      de, TILES
    ld      b, PART
    call    read_records        ; HL goes on
    pop     de
    jr      c, ti_stop
    push    hl
    ld      hl, TILES
    call    unpack
    push    de
    call    space_typed
    pop     de
    pop     hl
    jr      z, ti_stop
    pop     bc
    djnz    ti_loop
    ld      a, 1
    ld      (title_up), a
    ret
space_typed:                    ; Z: yes. A key pressed while the disk is read is in
    ld      c, 6                ; CP/M's type-ahead (or lost, if short and in a transfer)
    ld      e, $FF
    call    5
    cp      ' '
    ret     z
    or      a
    jr      nz, space_typed
    inc     a
    ret

; title_wait: if the picture is still there: music, and wait for a key.
title_wait:
    ld      a, (title_up)
    or      a
    ret     z
    call    music_go
    call    space_typed
    ret     z
    ld      a, 6
    ld      (where), a
    call    wait_key
    xor     a
    ld      (where), a
    ret
ti_stop:
    pop     bc
    ret
name_title:
    defm    "TITTEL  DAT"

; set_look: the colours and the splash of the tile set in memory.
set_look:
    ld      a, (lv_tiles)
    ld      b, a
    ld      hl, looks - LOOK_SIZE
    ld      de, LOOK_SIZE
sl_find:
    add     hl, de
    djnz    sl_find
    ld      a, (hl)             ; colour 0
    inc     hl
    push    hl
    call    pal_write           ; (B = 0)
    pop     hl
    ld      a, (hl)             ; colour 15
    inc     hl
    push    hl
    ld      b, 15
    call    pal_write
    pop     hl
    ld      (glow_from), hl
    ld      a, (hl)
    call    set_glow
    ld      hl, (glow_from)
    ld      de, 4
    add     hl, de
    ld      e, (hl)             ; the splash
    ld      hl, splash_was
    ld      a, (hl)
    cp      e
    ret     z
    ld      (hl), e
    ld      d, a                ; D -> E in the three frames
    ld      hl, SPLASH
    ld      b, 3 * CRAB_W * CRAB_H
sl_byte:
    push    bc
    ld      a, (hl)
    ld      b, 2
sl_half:
    ld      c, a
    and     $0F
    cp      d
    ld      a, c
    jr      nz, sl_keep
    and     $F0
    or      e
sl_keep:
    rrca
    rrca
    rrca
    rrca
    djnz    sl_half
    ld      (hl), a
    inc     hl
    pop     bc
    djnz    sl_byte
    ret

; glow_step: colour 7 goes through its four steps, half a second each. In most
; sets they are all the same, and then nothing is written.
glow_step:
    ld      a, (steps)
    rrca
    rrca
    and     3
    ld      hl, (glow_from)
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (hl)
set_glow:
    ld      hl, glow_now
    cp      (hl)
    ret     z
    ld      (hl), a
    ld      b, 7
    jp      pal_write

    SECTION data_low
splash_was:
    defb    6                   ; as drawn in tools\art_sprites.py

    SECTION bss
glow_from:  defs 2
title_up:   defs 1              ; the title picture is on the screen
glow_now:   defs 1              ; colour 7 as it is
