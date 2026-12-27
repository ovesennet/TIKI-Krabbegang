; KRABBEGANG - plat/keyboard.asm: the keyboard.
;
; Direct keyboard matrix scanning. Writing port $00 resets the scan to
; column Y1; each read of port $00 then returns the next column, active low.
;
; The whole matrix is sampled in one pass; keys (keys.inc) are then tested
; against that snapshot with kbd_test.

    INCLUDE "tiki.inc"
    INCLUDE "plat/keys.inc"

    PUBLIC  kbd_scan
    PUBLIC  kbd_test
    PUBLIC  kbd_matrix
    PUBLIC  kbd_flush

    SECTION code_low

; -----------------------------------------------------------------------------
; kbd_scan: sample all 12 columns into kbd_matrix (1 = pressed).
; Returns A = OR of every column, so Z means no key at all is down.
; Interrupts are off for the 0.2 ms it takes: the firmware's tick scans the
; keyboard too, and would move the column counter in the middle of the scan. A
; key that is held would then look released, and count as pressed twice.
; -----------------------------------------------------------------------------
kbd_scan:
    di
    out     (PORT_KBD), a       ; reset to column Y1
    ld      hl, kbd_matrix
    ld      bc, KBD_COLUMNS << 8 ; B = columns, C = any-key accumulator
ks_loop:
    in      a, (PORT_KBD)
    cpl
    ld      (hl), a
    inc     hl
    or      c
    ld      c, a
    djnz    ks_loop
    ei
    ld      a, c
    or      a
    ret

; -----------------------------------------------------------------------------
; kbd_test: A = key code from keys.inc. Returns NZ if that key was down at the
; last kbd_scan. Destroys A, B, HL.
; -----------------------------------------------------------------------------
kbd_test:
    ld      b, a
    rrca
    rrca
    rrca
    and     $1F                 ; column index
    ld      hl, kbd_matrix
    add     a, l
    ld      l, a
    jr      nc, kt_noc
    inc     h
kt_noc:
    ld      a, b
    and     7                   ; bit within the column
    ld      b, a
    ld      a, 1
    jr      z, kt_mask
kt_shift:
    add     a, a
    djnz    kt_shift
kt_mask:
    and     (hl)
    ret

; Drain CP/M's type-ahead so keys pressed in the game do not reach the prompt.
kbd_flush:
    ld      c, 6                ; BDOS direct console I/O
    ld      e, $FF              ; input, no wait
    call    5
    or      a
    jr      nz, kbd_flush
    ret

    SECTION bss
kbd_matrix:
    defs    KBD_COLUMNS
