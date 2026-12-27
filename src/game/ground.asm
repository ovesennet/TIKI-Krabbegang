; KRABBEGANG - game/ground.asm: the ground mask, and digging in it.
    INCLUDE "tiki.inc"
    PUBLIC  ground_init, ground_at, ground_edit, ground_look, gd_block
    EXTERN  tile_flags

    SECTION code_low
; ground_init: build the mask from the map: non-zero pixels of solid tiles.
ground_init:
    ld      hl, MAP
    ld      de, MASK
gn_cell:
    push    hl
    push    de
    ld      a, (hl)
    ld      c, a
    ld      b, 0
    ld      hl, tile_flags
    add     hl, bc
    ld      a, (hl)
    and     TF_SOLID
    ld      b, a
    ld      a, c
    ld      l, 0
    srl     a
    rr      l
    rra
    rr      l
    rra
    rr      l
    add     a, TILES / 256
    ld      h, a                ; HL = tile
    ld      c, 8
gn_line:
    push    bc
    ld      a, b
    ld      bc, 4 * 256         ; B = 4 bytes, C = the mask byte
    or      a
    jr      z, gn_store
gn_byte:
    ld      a, (hl)
    and     $0F
    add     a, $FF              ; carry = left pixel set
    rl      c
    ld      a, (hl)
    and     $F0
    add     a, $FF
    rl      c
    inc     hl
    djnz    gn_byte
gn_store:
    ld      a, c
    ld      (de), a
    ex      de, hl
    ld      bc, 32
    add     hl, bc
    ex      de, hl
    pop     bc
    dec     c
    jr      nz, gn_line
    pop     de
    pop     hl
    inc     hl
    inc     de
    ld      a, e
    and     31
    jr      nz, gn_cell
    push    hl                  ; next row of cells: 7 lines further down
    ld      hl, 7 * 32
    add     hl, de
    ex      de, hl
    pop     hl
    ld      a, d
    cp      (MASK + $4000) / 256
    jr      c, gn_cell
    ret

; ground_at: E = x in bytes (0-127), HL = line -> HL = mask byte, C = bit of
; that byte's left pixel. Destroys A, DE.
ground_at:
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      a, e
    rrca
    rrca
    and     $1F
    or      l
    ld      l, a
    ld      a, h
    add     a, MASK / 256
    ld      h, a
    ld      a, e
    and     3
    ld      c, $80
    ret     z
    ld      c, $20
    dec     a
    ret     z
    ld      c, $08
    dec     a
    ret     z
    ld      c, $02
    ret

; span: which bits 8 pixels from byte x cover. E = x -> D, E = bits in the
; mask byte and in the next one. Keeps HL, BC.
span:
    push    hl
    ld      a, e
    and     3
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, span_bits
    add     hl, de
    ld      d, (hl)
    inc     hl
    ld      e, (hl)
    pop     hl
    ret
span_bits:
    defb    $FF, $00, $3F, $C0, $0F, $F0, $03, $FC

; map_at: E = x, HL = line -> HL = its map cell. Keeps BC, DE.
map_at:
    ld      a, l
    and     $F8
    ld      l, a
    add     hl, hl
    add     hl, hl
    ld      a, e
    rrca
    rrca
    and     $1F
    or      l
    ld      l, a
    ld      a, h
    add     a, MAP / 256
    ld      h, a
    ret
; blocked: HL = map cell: NZ if the digger in question (gd_block) cannot dig it.
blocked:
    push    hl
    push    de
    ld      a, (hl)
    and     $7F
    ld      e, a
    ld      d, 0
    ld      hl, tile_flags
    add     hl, de
    ld      a, (gd_block)
    and     (hl)
    pop     de
    pop     hl
    ret

; ground_look: E = x, HL = line: those 8 pixels: A = 0 and Z: all empty; else
; bit 0 set, and bit 1 too if some of the ground there cannot be dug.
ground_look:
    push    hl
    push    de
    call    map_at
    ex      (sp), hl            ; the map cell on the stack, HL = x
    ex      de, hl
    pop     bc
    pop     hl
    push    bc
    push    de
    call    ground_at
    pop     de
    call    span                ; D, E = bits, HL -> mask
    ld      b, 0
    ld      a, (hl)
    and     d
    ld      d, a
    inc     hl
    ld      a, (hl)
    and     e
    ld      e, a
    pop     hl                  ; the map cell
    ld      a, d
    or      a
    call    nz, gk_part
    ld      a, e
    or      a
    jr      z, gk_done
    inc     hl
    call    gk_part
gk_done:
    ld      a, b
    or      a
    ret
gk_part:
    set     0, b
    call    blocked
    ret     z
    set     1, b
    ret

; ground_edit: 8 pixels from byte x = E, B lines from line HL: C = 0 clears
; them where gd_block allows it, 1 makes them ground. Marks the cells changed;
; the caller redraws.
ground_edit:
    push    bc
    push    hl
    push    de
    ld      a, h
    cp      2
    jr      nc, ge_skip         ; outside the level
    push    bc
    push    hl
    push    de
    call    map_at
    call    span
    bit     0, c
    jr      nz, ge_mark
    call    blocked
    jr      z, ge_second
    ld      d, 0
ge_second:
    ld      a, e
    or      a
    jr      z, ge_mark
    inc     hl
    call    blocked
    dec     hl
    jr      z, ge_mark
    ld      e, 0
ge_mark:
    ld      a, d
    or      a
    jr      z, ge_mark2
    set     7, (hl)
ge_mark2:
    ld      a, e
    or      a
    jr      z, ge_bits
    inc     hl
    set     7, (hl)
ge_bits:
    ld      b, d                ; B, C = the bits
    ld      c, e
    pop     de                  ; x
    pop     hl                  ; line
    push    bc
    call    ground_at
    pop     de
    pop     bc
    bit     0, c
    jr      nz, ge_set
    ld      a, d
    cpl
    and     (hl)
    ld      (hl), a
    ld      a, e
    or      a
    jr      z, ge_skip          ; the next byte is not touched
    inc     hl
    cpl
    and     (hl)
    ld      (hl), a
    jr      ge_skip
ge_set:
    ld      a, d
    or      (hl)
    ld      (hl), a
    ld      a, e
    or      a
    jr      z, ge_skip
    inc     hl
    or      (hl)
    ld      (hl), a
ge_skip:
    pop     de
    pop     hl
    inc     hl
    pop     bc
    djnz    ground_edit
    ret

    SECTION bss
gd_block:   defs 1              ; tile flags that stop the one digging
