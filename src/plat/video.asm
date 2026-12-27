; KRABBEGANG - plat/video.asm: mode 3, palette, video RAM mapping, scrolling.
; Callers of vram_on have interrupts off.
    INCLUDE "tiki.inc"
    PUBLIC  vid_init, vid_shutdown, vram_on, vram_off
    PUBLIC  scroll_hw, fill_lines, hw_scroll, pal_write

    SECTION code_high
vram_on:
    ld      a, (SYS_COPY)
    or      $08
    out     (PORT_SYSTEM), a
    ret
vram_off:
    ld      a, (SYS_COPY)
    out     (PORT_SYSTEM), a
    ret

; Clear video RAM with PUSH. Interrupts must stay off: SP is in video RAM.
vram_clear:
    di
    call    vram_on
    ld      (vc_sp), sp
    ld      sp, $8000
    ld      hl, 0
    ld      b, 0
vc_loop:
    REPT    64
    push    hl
    ENDR
    djnz    vc_loop
    ld      sp, (vc_sp)
    call    vram_off
    ei
    ret
vc_sp: defw 0

; fill_lines: B lines of colour bytes HL, the last of them ending at DE. PUSH
; writes a line in 0.18 ms. SP is in video RAM, so nothing may be called here.
fill_lines:
    di
    call    vram_on
    ld      (vc_sp), sp
    ex      de, hl
    ld      sp, hl
fl_line:
    REPT    64
    push    de
    ENDR
    djnz    fl_line
    ld      sp, (vc_sp)
    call    vram_off
    ei
    ret

; scroll_hw: A = lines (2 to 8 down the level, or minus that). CPU addresses
; in video RAM are relative to the latch, so the plain panel moves along: give
; it back its lost lines and its border. The caller has put the view's new lines
; where they come into view.
scroll_hw:
    ld      c, a
    ld      hl, hw_scroll
    add     a, (hl)
    ld      (hl), a
    call    set_scroll
    ld      a, c
    ld      de, 256 * 128       ; down: the last lines came from the view's top
    ld      b, a
    or      a
    jp      p, sh_fill
    neg                         ; up: the first ones from its bottom
    ld      b, a
    add     a, 210
    ld      d, a
    ld      e, 0
    srl     d
    rr      e
sh_fill:
    ld      hl, $EEEE
    call    fill_lines
    ld      hl, $5555
    ld      de, 210 * 128
    ld      b, 1
    call    fill_lines
    ld      hl, $6666
    ld      de, 209 * 128
    ld      b, 1
    jp      fill_lines
set_scroll:                     ; the AY select/data pair must not be split
    ld      e, a
    di
    ld      a, PSG_SCROLL
    out     (PORT_PSG_REG), a
    ld      a, e
    out     (PORT_PSG_DATA), a
    ei
    ret

    SECTION code_low
vid_init:
    ld      a, (MODE_COPY)
    ld      (old_mode), a
    ld      hl, BLINK_HOOK
    ld      de, old_hook
    ld      bc, 3
    di
    ldir
    ld      a, $C9
    ld      (BLINK_HOOK), a
    ld      a, PSG_SCROLL
    out     (PORT_PSG_REG), a
    in      a, (PORT_PSG_DATA)
    ld      (old_scroll), a
    ei
    xor     a
    ld      (hw_scroll), a
    call    set_scroll
    call    vram_clear
    ld      a, $30
    call    set_mode
    ld      hl, palette
    jr      set_palette
vid_shutdown:
    call    vram_clear
    ld      hl, palette_text
    call    set_palette
    ld      a, (old_mode)
    and     $30
    call    set_mode
    ld      a, (old_scroll)
    call    set_scroll
    di
    ld      hl, old_hook
    ld      de, BLINK_HOOK
    ld      bc, 3
    ldir
    ei
    ret
set_mode:                       ; A = mode bits (5:4)
    ld      b, a
    ld      hl, MODE_COPY
    di
    ld      a, (hl)
    and     $4F
    or      b
    ld      (hl), a
    out     (PORT_MODE), a
    ei
    ret
set_palette:                    ; HL = 16 bytes RRRGGGBB
    ld      b, 0
sp_loop:
    ld      a, (hl)
    inc     hl
    push    hl
    call    pal_write
    pop     hl
    inc     b
    bit     4, b
    jr      z, sp_loop
    ret
pal_write:                      ; entry B = colour A; strobe spans a line end
    cpl
    ld      e, a
    ld      hl, MODE_COPY
    di
    ld      a, (hl)
    and     $7F
    out     (PORT_MODE), a
    ld      a, e
    out     (PORT_PALETTE), a
    ld      a, (hl)
    and     $70
    or      b
    out     (PORT_MODE), a
    or      $80
    out     (PORT_MODE), a
    ld      c, 18
pal_wait:
    dec     c
    jp      nz, pal_wait
    and     $7F
    out     (PORT_MODE), a
    ld      (hl), a
    ei
    ret

    SECTION data_low
palette:                        ; docs/TECHNICAL.md, Palette
    defb    $21, $49, $92, $F5, $E9, $12, $5B, $EC
    defb    $FC, $FE, $A2, $44, $00, $FF, $06, $AD
palette_text:
    defb    0, 255, 0, 255, 0, 255, 0, 255, 0, 255, 0, 255, 0, 255, 0, 255

    SECTION bss
old_mode:   defs 1
old_scroll: defs 1
old_hook:   defs 3
hw_scroll:  defs 1
