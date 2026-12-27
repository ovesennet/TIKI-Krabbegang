; KRABBEGANG - game/save.asm: which levels are open and the best results, in
; KRABBE.SAV: "KG1", 0, levels open, 3 free, 40 best results (per cent + 1,
; 0 = never won), ..., and a check byte last.
    INCLUDE "tiki.inc"
    PUBLIC  save_load, save_result, sv_opened, sv_best, save_failed
    EXTERN  file_open, file_make, file_close, file_read, file_write, dos_reset
    EXTERN  level_no, n_levels, percent

    SECTION code_low
; save_load: a missing or damaged file means a new player. Carry: a disk error; the
; progress may well be there, so do not go on, or the next win writes over it.
save_load:
    ld      hl, name_save
    call    file_open
    jr      c, sl_failed
    ld      hl, 0
    ld      de, sv_data
    call    file_read
    jr      nc, sl_check
sl_failed:
    inc     a
    scf
    ret     z
    jr      sl_new
sl_check:
    ld      hl, sv_data
    ld      de, sv_mark
    ld      b, 4
sl_mark:
    ld      a, (de)
    cp      (hl)
    jr      nz, sl_new
    inc     hl
    inc     de
    djnz    sl_mark
    call    check_byte
    cp      (hl)
    jr      nz, sl_new
    ld      a, (sv_opened)
    dec     a
    cp      MAX_LEVELS
    ccf
    ret     nc
sl_new:
    ld      hl, sv_data
    ld      de, sv_data + 1
    ld      bc, 127
    ld      (hl), 0
    ldir
    ld      hl, sv_mark
    ld      de, sv_data
    ld      bc, 5
    ldir
    or      a
    ret
sv_mark:
    defb    "KG1", 0, 1
check_byte:                     ; A = the check of 127 bytes, HL -> the last
    ld      hl, sv_data
    ld      bc, 127 * 256 + $55
cb_loop:
    ld      a, c
    rlca
    add     a, (hl)
    ld      c, a
    inc     hl
    djnz    cb_loop
    ret

; save_result: the level was won. Notes it, and writes the file if that is
; anything new, or if the last try failed. save_failed = 1 if it could not be
; written.
save_result:
    call    percent
    inc     a
    ld      c, a
    ld      a, (level_no)
    ld      e, a
    ld      d, 0
    ld      hl, sv_best
    add     hl, de
    ld      a, (save_failed)
    ld      b, a                ; B = anything to write?
    ld      a, (hl)
    cp      c
    jr      nc, sr_open
    ld      (hl), c
    inc     b
sr_open:                        ; open the next level, if there is one
    ld      a, e
    add     a, 2
    ld      c, a
    ld      a, (n_levels)
    cp      c
    jr      c, sr_write
    ld      hl, sv_opened
    ld      a, (hl)
    cp      c
    jr      nc, sr_write
    ld      (hl), c
    inc     b
sr_write:
    ld      a, b
    or      a
    ret     z
    xor     a
    ld      (save_failed), a
    call    check_byte
    ld      (hl), a
    call    save_write
    ret     nc
    call    dos_reset           ; perhaps the disk was swapped: once more
    call    save_write
    ret     nc
    ld      a, 1
    ld      (save_failed), a
    ret
save_write:
    ld      hl, name_save
    call    file_open
    jr      nc, sw_there
    or      a                   ; make it only if it is not there
    scf
    ret     nz
    ld      hl, name_save
    call    file_make
    ret     c
sw_there:
    ld      hl, 0
    ld      de, sv_data
    call    file_write
    ret     c
    jp      file_close

name_save:
    defm    "KRABBE  SAV"

    SECTION bss
save_failed: defs 1
sv_data:    defs 128
    defc    sv_opened = sv_data + 4
    defc    sv_best = sv_data + 8
