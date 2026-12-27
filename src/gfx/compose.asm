; KRABBEGANG - gfx/compose.asm: the compose-box renderer.
;
; Every picture change goes through draw_box: ground and every crab touching
; the box are put together in STAGE, then copied to video RAM once. Each pixel
; is therefore written straight from its old to its new final value: no
; flicker, and overlapping crabs cannot damage each other.
;
; Boxes are x0 <= x < x1 in bytes (0-128) and y0 <= y < y1 in view lines plus
; BIAS (16-224). Crabs are drawn in index order in every box.
    INCLUDE "tiki.inc"
    PUBLIC  gfx_init, prep_view, draw_crabs, draw_box, make_strip, show_strip, draw_view, view_shift, view_again
    PUBLIC  cur_x, cur_v, cur_col
    PUBLIC  scroll, va_x, va_y, va_sl, va_sh
    EXTERN  vram_on, vram_off, crabs, poll, tile_flags

    SECTION code_low
gfx_init:                       ; NMASK: which nibbles of a byte are zero
    ld      hl, NMASK
gi_loop:
    ld      b, 0
    ld      a, l
    and     $0F
    jr      nz, gi_low
    ld      b, $0F
gi_low:
    ld      a, l
    and     $F0
    ld      a, b
    jr      nz, gi_high
    or      $F0
gi_high:
    ld      (hl), a
    inc     l
    jr      nz, gi_loop
    ret

; -----------------------------------------------------------------------------
; prep_view: from the crab records and scroll, fill the view arrays: position
; now (va_y = 0: not in view) and the box covering the old and new picture.
; -----------------------------------------------------------------------------
prep_view:
    ld      ix, crabs
    ld      iy, va_x
    ld      b, NCRAB
pv_loop:
    push    bc
    ld      (iy + 32), 0        ; va_y
    ld      e, (ix + 7)         ; old position
    ld      d, (ix + 8)
    ld      c, (ix + 6)
    call    pv_view             ; A = biased top line or 0
    ld      (pv_oldy), a
    ld      a, c
    ld      (pv_oldx), a
    xor     a
    ld      h, a
    ld      a, (ix + 0)
    or      a
    jr      z, pv_noton         ; no crab in this slot now
    ld      e, (ix + 2)
    ld      d, (ix + 3)
    call    pv_view
    ld      h, a
pv_noton:
    ld      (iy + 32), h        ; va_y
    ld      l, (ix + 1)
    ld      (iy + 0), l         ; va_x
    ld      a, (ix + 9)
    ld      (iy + 64), a        ; va_sl
    ld      a, (ix + 10)
    ld      (iy + 96), a        ; va_sh
    ; the box: union of the valid ones of (oldx, oldy) and (L, H)
    push    iy
    ld      de, 128
    add     iy, de              ; IY -> bx0; +32 bx1, +64 by0, +96 by1
    ld      a, (pv_oldy)
    ld      d, a
    ld      a, (pv_oldx)
    ld      e, a
    ld      a, d
    or      h
    ld      c, 1                ; 1: nothing to draw
    jr      z, pv_done
    ld      a, d
    or      a
    jr      nz, pv_hasold
    ex      de, hl              ; old invisible: use the new for both
    ld      h, d
    ld      l, e
pv_hasold:
    ld      a, h
    or      a
    jr      nz, pv_both
    ld      h, d
    ld      l, e
pv_both:
    ld      a, e                ; x0 = min, x1 = max + 4
    cp      l
    jr      c, pv_x0
    ld      a, l
pv_x0:
    ld      (iy + 0), a
    ld      a, e
    cp      l
    jr      nc, pv_x1
    ld      a, l
pv_x1:
    add     a, CRAB_W
    ld      (iy + 32), a
    ld      a, d                ; y0 = max(min, 16), y1 = min(max + 10, 224)
    cp      h
    jr      c, pv_y0
    ld      a, h
pv_y0:
    cp      BIAS
    jr      nc, pv_y0c
    ld      a, BIAS
pv_y0c:
    ld      (iy + 64), a
    ld      b, a
    ld      a, d
    cp      h
    jr      nc, pv_y1
    ld      a, h
pv_y1:
    add     a, CRAB_H
    cp      BIAS + VIEW_H
    jr      c, pv_y1c
    ld      a, BIAS + VIEW_H
pv_y1c:
    ld      (iy + 96), a
    ld      c, 0
    cp      b                   ; empty after clipping?
    jr      z, pv_empty
    jr      nc, pv_done
pv_empty:
    ld      c, 1
pv_done:
    dec     c
    jr      nz, pv_box
    ld      (iy + 64), 255      ; by0: no box
pv_box:
    pop     iy
    ld      a, (ix + 1)         ; the new picture is the next step's old one
    ld      (ix + 6), a
    ld      a, (ix + 2)
    ld      (ix + 7), a
    ld      a, (ix + 3)
    ld      (ix + 8), a
    ld      a, (ix + 0)
    or      a
    jr      nz, pv_next
    ld      (ix + 8), $7F       ; far away: no old picture
pv_next:
    ld      de, 16
    add     ix, de
    inc     iy
    pop     bc
    dec     b
    jp      nz, pv_loop
    ret
; DE = world line of the feet -> A = view line of the head + BIAS, or 0 if no
; part is in view. Keeps C, HL.
pv_view:
    push    hl
    ex      de, hl
    ld      de, (scroll)
    or      a
    sbc     hl, de
    ld      de, BIAS - (CRAB_H - 1)
    add     hl, de
    ld      a, h
    or      a
    jr      nz, pvv_out
    ld      a, l
    cp      BIAS - CRAB_H + 1
    jr      c, pvv_out
    cp      BIAS + VIEW_H
    jr      nc, pvv_out
    pop     hl
    ret
pvv_out:
    xor     a
    pop     hl
    ret

; view_again: scroll has jumped: work out all view lines anew, with no boxes
; left to draw. The caller draws the whole view.
view_again:
    ld      ix, crabs
    ld      hl, va_y
    ld      b, NCRAB
vg_loop:
    ld      a, (ix + 0)
    or      a
    jr      z, vg_store
    ld      e, (ix + 2)
    ld      d, (ix + 3)
    call    pv_view
vg_store:
    ld      (hl), a
    ld      a, l
    add     a, va_by0 - va_y
    ld      l, a
    ld      (hl), 255
    sub     va_by0 - va_y - 1
    ld      l, a
    ld      de, 16
    add     ix, de
    djnz    vg_loop
    ret

; view_shift: the view moved C lines down the level (C < 0: up): move the crabs'
; view lines and the boxes still to be drawn along with the picture.
view_shift:
    ld      hl, va_by0
    ld      b, NCRAB
vs_box:
    ld      a, (hl)
    cp      255
    jr      z, vs_boxnext
    sub     c
    cp      BIAS
    jr      nc, vs_y0
    ld      a, BIAS
vs_y0:
    ld      d, a
    set     5, l                ; by1 is 32 bytes on
    ld      a, (hl)
    sub     c
    cp      BIAS + VIEW_H
    jr      c, vs_y1
    ld      a, BIAS + VIEW_H
vs_y1:
    ld      (hl), a
    res     5, l
    ld      e, a
    ld      a, d
    cp      e
    jr      c, vs_keep
    ld      a, 255              ; nothing of it left in view
vs_keep:
    ld      (hl), a
vs_boxnext:
    inc     l
    djnz    vs_box
    ld      ix, crabs
    ld      hl, va_y
    ld      b, NCRAB
vs_crab:
    ld      a, (hl)
    or      a
    jr      z, vs_look
    sub     c
    cp      BIAS - CRAB_H + 1
    jr      c, vs_out
    cp      BIAS + VIEW_H
    jr      c, vs_store
vs_out:
    xor     a
    jr      vs_store
vs_look:                        ; was out of view: is it now?
    ld      a, (ix + 0)
    or      a
    jr      z, vs_store
    ld      e, (ix + 2)
    ld      d, (ix + 3)
    call    pv_view
vs_store:
    ld      (hl), a
    inc     l
    ld      de, 16
    add     ix, de
    djnz    vs_crab
    ret

    SECTION code_high
; -----------------------------------------------------------------------------
; draw_crabs: redraw every crab's box, taking in later crabs' boxes as long as
; the union fits the stage. They need not touch: a few more bytes of ground
; cost less than another box. A taken or empty box has va_by0 = 255.
; -----------------------------------------------------------------------------
draw_crabs:
    xor     a
dc_next:
    ld      (dc_cur), a
    add     a, 192
    ld      l, a
    ld      h, va_x / 256
    ld      a, (hl)             ; by0
    cp      255
    jr      z, dc_skip
    push    hl
    ld      (cby0), a
    sub     BIAS
    ld      e, a                ; E = y0 - 16 for the quick test
    ld      a, l
    add     a, 32
    ld      l, a
    ld      a, (hl)
    ld      (cby1), a
    sub     e
    ld      c, a                ; C = 16 + height
    ld      a, l
    sub     96
    ld      l, a
    ld      a, (hl)
    ld      (cbx0), a
    ld      a, l
    add     a, 32
    ld      l, a
    ld      a, (hl)
    ld      (cbx1), a
    pop     hl
    ld      a, (dc_cur)
    ld      b, a
    ld      a, NCRAB - 1
    sub     b
    jr      z, dc_draw
    ld      b, a
    inc     l
dc_scan:                        ; 42 T for each box far away in y
    ld      a, (hl)
    sub     e
    cp      c
    call    c, dc_try
    inc     l
    djnz    dc_scan
dc_draw:
    ld      bc, (cbx0)
    ld      de, (cby0)
    call    draw_box
    call    poll                ; may move the view and the boxes left to draw
dc_skip:
    ld      a, (dc_cur)
    inc     a
    cp      NCRAB
    jr      c, dc_next
    ret

; dc_try: HL -> by0 of a box that may fit. Take it in if the union does.
; Keeps B and HL; updates C and E.
dc_try:
    push    hl
    push    bc
    ld      a, (cby0)
    cp      (hl)
    jr      c, dt_y0
    ld      a, (hl)
dt_y0:
    ld      d, a
    ld      a, l
    add     a, 32
    ld      l, a
    ld      a, (cby1)
    cp      (hl)
    jr      nc, dt_y1
    ld      a, (hl)
dt_y1:
    ld      e, a                ; D, E = union y0, y1
    sub     d
    cp      BOX_H + 1
    jr      nc, dt_no
    ld      a, l
    sub     96
    ld      l, a
    ld      a, (cbx0)
    cp      (hl)
    jr      c, dt_x0
    ld      a, (hl)
dt_x0:
    ld      b, a
    ld      a, l
    add     a, 32
    ld      l, a
    ld      a, (cbx1)
    cp      (hl)
    jr      nc, dt_x1
    ld      a, (hl)
dt_x1:
    ld      c, a                ; B, C = union x0, x1
    ld      a, b                ; counted from the first tile, so that a crab at
    and     $FC                 ; the right edge stays in its stage row
    neg
    add     a, c
    cp      BOX_W + 1
    jr      nc, dt_no
    ld      a, b
    ld      (cbx0), a
    ld      a, c
    ld      (cbx1), a
    ld      a, d
    ld      (cby0), a
    ld      a, e
    ld      (cby1), a
    pop     bc
    pop     hl
    ld      (hl), 255
    jr      dt_limits
dt_no:
    pop     bc
    pop     hl
dt_limits:
    ld      a, (cby0)
    sub     BIAS
    ld      e, a
    ld      a, (cby1)
    sub     e
    ld      c, a
    ret

; draw_view: the whole view. draw_strip: its full width, lines E to D (+ BIAS).
draw_view:
    ld      de, (BIAS + 8) * 256 + BIAS
dv_loop:
    push    de
    call    draw_strip
    pop     de
    ld      a, d
    ld      e, a
    add     a, 8
    ld      d, a
    cp      BIAS + VIEW_H + 1
    jr      c, dv_loop
    ret
draw_strip:
    ld      bc, BOX_W * 256     ; x0 = 0, x1 = 24
dr_loop:
    push    bc
    push    de
    call    draw_box
    pop     de
    pop     bc
    ld      a, b
    ld      c, a
    cp      128
    ret     z
    add     a, BOX_W
    ld      b, a
    cp      129
    jr      c, dr_loop
    ld      b, 128
    jr      dr_loop

; make_strip: as draw_strip, but to STRIP: at most STRIP_H lines, from an even one.
make_strip:
    ld      hl, (STRIP & $FF00) + $16   ; LD D, STRIP / 256: as long as SRL D, and
    ld      (db_high), hl       ; drawing the crabs costs nothing more
    call    draw_strip
    ld      hl, $3ACB           ; SRL D
    ld      (db_high), hl
    ret
; show_strip: B * 2 lines from STRIP to line D * 2.
show_strip:
    ld      c, 0
    ld      e, c
    ld      hl, STRIP
    di
    call    vram_on
ss_loop:
    REPT    16
    ldi
    ENDR
    jp      pe, ss_loop
    call    vram_off
    ei
    ret

; -----------------------------------------------------------------------------
; draw_box: C = x0, B = x1, E = y0, D = y1. At most BOX_W x BOX_H.
; -----------------------------------------------------------------------------
draw_box:
    ld      (bx0), bc           ; bx0, bx1
    ld      (by0), de           ; by0, by1
    ld      a, d
    sub     e
    ld      (bh), a
    ld      (rows_left), a
    ld      a, c
    and     $FC
    ld      (tcol), a           ; first byte of the first tile
    rrca
    rrca
    ld      l, a
    ld      (tx0), a
    ld      a, b
    dec     a
    rrca
    rrca
    and     $3F
    sub     l
    inc     a
    ld      (ntx), a            ; tiles across, 1-6
    ld      a, e
    sub     BIAS
    ld      l, a
    ld      h, 0
    ld      de, (scroll)
    add     hl, de
    ld      (wy), hl            ; level line of the box's first line
    ld      hl, STAGE + MARGIN_Y * 32 + MARGIN_X
    ld      (srow), hl

    ; --- ground, one row of cells at a time ---
db_row:
    ld      hl, (wy)
    ld      a, l
    and     7
    ld      c, a
    add     a, a
    add     a, a
    ld      (tline4), a
    ld      a, 8
    sub     c
    ld      b, a                ; lines left in this tile row
    ld      a, (rows_left)
    cp      b
    jr      nc, db_n
    ld      b, a
db_n:
    ld      a, b
    ld      (nlines), a
    ld      a, l                ; map cell = MAP + (wy & ~7) * 4 + tx0
    and     $F8
    ld      l, a
    add     hl, hl
    add     hl, hl
    ld      a, (tx0)
    or      l
    ld      l, a
    ld      de, MAP
    add     hl, de
    ld      de, (srow)
    ld      a, (ntx)
db_cell:
    ld      (cells), a
    push    hl
    push    de
    ld      a, (hl)
    or      a
    jp      z, db_empty         ; tile 0, unchanged: sky
    ld      b, a
    and     $7F
    ld      l, 0                ; tile * 32
    srl     a
    rr      l
    rra
    rr      l
    rra
    rr      l
    add     a, TILES / 256
    ld      h, a
    ld      a, (tline4)
    or      l
    ld      l, a
    bit     7, b
    jp      nz, db_changed
    ld      a, (nlines)
    ld      b, a
    ld      c, $FF              ; so LDI never borrows from B
db_copy:
    ldi
    ldi
    ldi
    ldi
    ld      a, e
    add     a, 28
    ld      e, a
    jr      nc, db_copy1
    inc     d
db_copy1:
    djnz    db_copy
db_celldone:
    pop     de
    pop     hl
    inc     hl
    ld      a, e
    add     a, 4
    ld      e, a
    ld      a, (cells)
    dec     a
    jr      nz, db_cell
    ; next row of cells
    ld      a, (nlines)
    ld      c, a
    ld      b, 0
    ld      hl, (wy)
    add     hl, bc
    ld      (wy), hl
    ld      l, a                ; srow += n * 32
    ld      h, b
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      de, (srow)
    add     hl, de
    ld      (srow), hl
    ld      a, (rows_left)
    sub     c
    ld      (rows_left), a
    jp      nz, db_row
    jp      db_crabs

db_empty:                       ; 51 or 64 T a line, against 104 for a copy
    ex      de, hl
    ld      a, (nlines)
    ld      b, a
    ld      c, 0
    ld      de, 29
    cp      8
    jr      nz, dbe_line
    REPT    8
    ld      (hl), c
    inc     l
    ld      (hl), c
    inc     l
    ld      (hl), c
    inc     l
    ld      (hl), c
    add     hl, de
    ENDR
    jp      db_celldone
dbe_line:
    ld      (hl), c
    inc     l
    ld      (hl), c
    inc     l
    ld      (hl), c
    inc     l
    ld      (hl), c
    add     hl, de
    djnz    dbe_line
    jp      db_celldone

    ; A changed cell of ground: tile pixels where the mask is set, driftwood
    ; where the mask is set but the tile is empty, background elsewhere.
    ; Of decoration: driftwood where the mask is set, else the tile.
db_changed:
    push    hl                  ; tile line
    push    de                  ; stage
    ld      a, b
    and     $7F
    ld      e, a
    ld      d, 0
    ld      hl, tile_flags
    add     hl, de
    ld      a, (hl)
    and     TF_SOLID
    ld      (solid), a
    ld      a, (wy)
    rrca
    ld      a, PLANK_TOP
    jr      nc, dbm_plank
    ld      a, PLANK_LOW
dbm_plank:
    ld      (plank), a
    ld      hl, (wy)
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      a, (cells)          ; column = tx0 + ntx - cells
    ld      c, a
    ld      a, (ntx)
    sub     c
    ld      c, a
    ld      a, (tx0)
    add     a, c
    add     a, l
    ld      l, a                ; (32-byte lines: no carry)
    ld      de, MASK
    add     hl, de
    pop     de
    ex      (sp), hl            ; HL = tile, (SP) = mask
    ld      a, (nlines)
    ld      b, a
dbm_line:
    ex      (sp), hl
    ld      c, (hl)
    ld      a, l
    add     a, 32
    ld      l, a
    jr      nc, dbm_nc
    inc     h
dbm_nc:
    ex      (sp), hl
    push    bc
    ld      a, (solid)
    or      a
    ld      a, c
    jp      z, dbm_deco
    or      a
    jr      nz, dbm_ground
    REPT    4                   ; all dug away
    ld      (de), a
    inc     hl
    inc     e
    ENDR
    jp      dbm_next
dbm_ground:                     ; the tile, with driftwood where it is empty
    ld      b, NMASK / 256
    ld      a, (plank)
    cp      PLANK_TOP
    jr      nz, dbm_low
    REPT    4
    ld      c, (hl)
    ld      a, (bc)
    and     PLANK_TOP
    or      c
    ld      (de), a
    inc     hl
    inc     e
    ENDR
    jr      dbm_cut
dbm_low:
    REPT    4
    ld      c, (hl)
    ld      a, (bc)
    and     PLANK_LOW
    or      c
    ld      (de), a
    inc     hl
    inc     e
    ENDR
dbm_cut:                        ; then away with what the mask does not have
    pop     bc
    push    bc
    ld      a, c
    inc     a
    jp      z, dbm_next
    push    hl
    ld      h, d
    ld      a, e
    sub     4
    ld      l, a
    REPT    4
    xor     a                   ; two mask bits -> $0F / $F0
    sla     c
    jr      nc, $ + 4
    ld      a, $0F
    sla     c
    jr      nc, $ + 4
    or      $F0
    and     (hl)
    ld      (hl), a
    inc     l
    ENDR
    pop     hl
    jp      dbm_next
dbm_deco:
    or      a
    jr      nz, dbm_built
    REPT    4                   ; nothing built on this line
    ld      a, (hl)
    ld      (de), a
    inc     hl
    inc     e
    ENDR
    jr      dbm_next
dbm_built:
    ld      b, 4
dbm_byte:
    push    bc
    ld      b, 0                ; two mask bits -> $0F / $F0
    bit     7, c
    jr      z, dbm_l
    ld      b, $0F
dbm_l:
    bit     6, c
    jr      z, dbm_r
    ld      a, b
    or      $F0
    ld      b, a
dbm_r:
    ld      a, b
    cpl
    and     (hl)
    ld      c, a
    ld      a, (plank)
    and     b
    or      c
    ld      (de), a
    pop     bc
    inc     hl
    inc     e
    rlc     c
    rlc     c
    djnz    dbm_byte
dbm_next:
    pop     bc
    ld      a, (plank)
    xor     PLANK_TOP ^ PLANK_LOW
    ld      (plank), a
    ld      a, e
    add     a, 28
    ld      e, a
    jr      nc, dbm_ne
    inc     d
dbm_ne:
    dec     b
    jp      nz, dbm_line
    pop     hl
    jp      db_celldone

    ; --- crabs ---
db_crabs:
    ld      a, (by0)
    sub     MARGIN_Y
    ld      e, a
    ld      a, (bh)
    add     a, MARGIN_Y
    ld      c, a
    ld      hl, va_y
    ld      b, NCRAB / 4
db_find:
    REPT    4
    ld      a, (hl)             ; 0 (not in view) never passes: E >= 6
    sub     e
    cp      c
    call    c, db_overlay
    inc     l
    ENDR
    djnz    db_find
    ld      a, (cur_col)
    or      a
    call    nz, db_cursor

    ; --- to video RAM ---
    ld      hl, (bx0)           ; L = x0, H = x1
    ld      a, h
    sub     l
    ld      c, a                ; width
    ld      a, 32
    sub     c
    ld      (bl_src + 1), a
    ld      a, 128
    sub     c
    ld      (bl_dst + 1), a
    ld      a, BOX_W            ; enter the LDI run so that C of them are left
    sub     c
    add     a, a
    ld      e, a
    ld      d, 0
    ld      hl, bl_ldi
    add     hl, de
    ld      (bl_enter + 1), hl
    ld      (bl_again + 1), hl
    ld      a, (by0)            ; to = (y0 - BIAS) * 128 + x0
    sub     BIAS
    ld      d, a
    ld      e, 0
db_high:
    srl     d                   ; (LD D, STRIP / 256 for make_strip)
    rr      e
    ld      a, (bx0)
    or      e
    ld      e, a
    ld      a, (tcol)           ; from = the box in the stage
    ld      c, a
    ld      a, (bx0)
    sub     c
    ld      hl, STAGE + MARGIN_Y * 32 + MARGIN_X
    add     a, l
    ld      l, a
    di
    call    vram_on
    ld      a, (bh)
bl_enter:
    jp      0
bl_ldi:
    REPT    BOX_W
    ldi
    ENDR
bl_src:
    ld      bc, 0
    add     hl, bc
    ex      de, hl
bl_dst:
    ld      bc, 0
    add     hl, bc
    ex      de, hl
    dec     a
bl_again:
    jp      nz, 0
    call    vram_off
    ei
    ret

; The cursor's corners, if it meets the box. They may land outside the box but
; stay in the stage's margins (one row above it, the kernel's last, unused, 32
; bytes, and one below).
db_cursor:
    ld      a, (by0)
    ld      c, a
    ld      a, (cur_v)
    sub     c
    add     a, CUR_H - 1
    ld      e, a
    ld      a, (bh)
    add     a, CUR_H - 2
    cp      e
    ret     c                   ; above or below
    ld      a, (bx0)
    ld      c, a
    ld      a, (bx1)
    sub     c
    add     a, CUR_W - 2
    ld      b, a
    ld      a, (cur_x)
    sub     c
    add     a, CUR_W - 1
    ld      c, a
    ld      a, b
    cp      c
    ret     c                   ; beside
    ld      l, e                ; HL = STAGE + (MARGIN_Y + cur_v - y0) * 32 ...
    ld      h, 0
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    add     hl, hl
    ld      de, STAGE + (MARGIN_Y - CUR_H + 1) * 32 + MARGIN_X
    add     hl, de
    ld      a, (tcol)
    ld      e, a
    ld      a, (cur_x)          ; ... + cur_x - tcol, from -5 up
    sub     e
    ld      e, a
    rlca
    sbc     a, a
    ld      d, a
    add     hl, de
    ld      de, cur_shape
    ld      a, (cur_col)
    ld      c, a
    ld      b, 16
dcu_loop:
    ld      a, (de)
    inc     de
    add     a, l
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ld      a, (de)             ; the pixels: $0F, $F0 or both
    cpl
    and     (hl)
    ld      (hl), a
    ld      a, (de)
    inc     de
    and     c
    or      (hl)
    ld      (hl), a
    djnz    dcu_loop
    ret
cur_shape:                      ; bytes on from the last one, pixels
    defb    0, $FF, 1, $0F, 3, $F0, 1, $FF
    defb    27, $0F, 5, $F0, 27, $0F, 5, $F0
    defb    219, $0F, 5, $F0, 27, $0F, 5, $F0
    defb    27, $FF, 1, $0F, 3, $F0, 1, $FF

; A crab whose lines meet the box. A = its first stage row, HL -> va_y entry.
; Keeps B, C, E, HL.
db_overlay:
    push    hl
    push    bc
    push    de
    ld      d, a
    ld      a, l
    sub     32
    ld      l, a                ; va_x
    ld      a, (bx0)
    ld      c, a
    ld      a, (bx1)
    sub     c
    add     a, CRAB_W - 1
    ld      b, a                ; width + 3
    ld      a, (hl)
    sub     c
    add     a, CRAB_W - 1
    cp      b
    jp      nc, ovl_out         ; beside the box
    ld      a, (tcol)
    ld      c, a
    ld      a, (hl)
    sub     c
    add     a, MARGIN_X
    ld      c, a                ; stage column
    ld      a, l
    add     a, 64
    ld      l, a
    ld      e, (hl)             ; sprite, low
    add     a, 32
    ld      l, a
    ld      b, (hl)             ; sprite, high
    ld      a, d                ; stage = STAGE + row * 32 + column
    rrca
    rrca
    rrca
    ld      d, a
    and     $E0
    or      c
    ld      l, a
    ld      a, d
    and     $1F
    add     a, STAGE / 256
    ld      h, a
    ld      d, b
    ld      b, NMASK / 256
    REPT    CRAB_H
    ld      a, (de)
    ld      c, a
    ld      a, (bc)             ; keep the stage where the sprite is 0
    and     (hl)
    or      c
    ld      (hl), a
    inc     e                   ; (no frame crosses a page)
    inc     l
    ld      a, (de)
    ld      c, a
    ld      a, (bc)             ; keep the stage where the sprite is 0
    and     (hl)
    or      c
    ld      (hl), a
    inc     e                   ; (no frame crosses a page)
    inc     l
    ld      a, (de)
    ld      c, a
    ld      a, (bc)             ; keep the stage where the sprite is 0
    and     (hl)
    or      c
    ld      (hl), a
    inc     e                   ; (no frame crosses a page)
    inc     l
    ld      a, (de)
    ld      c, a
    ld      a, (bc)             ; keep the stage where the sprite is 0
    and     (hl)
    or      c
    ld      (hl), a
    inc     e                   ; (no frame crosses a page)
    inc     l
    ld      a, l
    add     a, 32 - CRAB_W
    ld      l, a
    adc     a, h
    sub     l
    ld      h, a
    ENDR
ovl_out:
    pop     de
    pop     bc
    pop     hl
    ret

    SECTION bss_view            ; page aligned (main.asm)
va_x:    defs NCRAB
va_y:    defs NCRAB
va_sl:   defs NCRAB
va_sh:   defs NCRAB
va_bx0:  defs NCRAB
va_bx1:  defs NCRAB
va_by0:  defs NCRAB
va_by1:  defs NCRAB
    SECTION bss
scroll:  defs 2                 ; level line at the top of the view
bx0:     defs 1
bx1:     defs 1
by0:     defs 1
by1:     defs 1
bh:      defs 1
rows_left: defs 1
nlines:  defs 1
tcol:    defs 1
tx0:     defs 1
ntx:     defs 1
tline4:  defs 1
cells:   defs 1
wy:      defs 2
srow:    defs 2
dc_cur:  defs 1
cbx0:    defs 1                 ; the box being gathered
cbx1:    defs 1
cby0:    defs 1
cby1:    defs 1
solid:   defs 1
plank:   defs 1
cur_x:   defs 1                 ; cursor: left byte
cur_v:   defs 1                 ; top view line + BIAS
cur_col: defs 1                 ; colour, both nibbles; 0 = none
pv_oldx: defs 1
pv_oldy: defs 1
