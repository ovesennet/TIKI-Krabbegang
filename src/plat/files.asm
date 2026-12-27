; KRABBEGANG - plat/files.asm: CP/M files, a 128-byte record at a time.
;
; Every call returns carry when it failed. CP/M itself would print "Bdos Err"
; and leave the program when a disk is write protected, swapped or bad; while
; the game runs, its four error vectors lead back here instead.
; Call only with normal memory mapping: BDOS works in both ends of memory.
    INCLUDE "tiki.inc"
    PUBLIC  dos_init, dos_shutdown, dos_reset
    PUBLIC  file_open, file_make, file_close, file_read, file_write, file_size, fcb

    EXTERN  snd_finish

BDOS        equ $0005
F_RESET     equ 13
F_SELECT    equ 14
F_OPEN      equ 15
F_CLOSE     equ 16
F_MAKE      equ 22
F_DRIVE     equ 25
F_DMA       equ 26
F_READ      equ 33              ; random
F_WRITE     equ 34
F_SIZE      equ 35

    SECTION code_low
dos_init:
    ld      c, F_DRIVE
    call    dos
    ld      (drive), a
    ; the vectors: bad sector, bad drive, disk and file read only. Take them
    ; only if they look as they should: each points to LD HL,message in BDOS.
    ld      hl, (BDOS + 1)
    inc     hl
    inc     hl
    inc     hl
    ld      (vectors), hl
    ld      b, 4
di_check:
    ld      e, (hl)
    inc     hl
    ld      d, (hl)
    inc     hl
    ld      a, (BDOS + 2)
    cp      d
    jr      z, di_near
    inc     a
    cp      d
    jr      nz, di_other
di_near:
    ld      a, (de)
    cp      $21
    jr      nz, di_other
    djnz    di_check
    ld      hl, (vectors)
    ld      de, old_vectors
    ld      bc, 8
    ldir
    ld      hl, (vectors)
    ld      b, 4
di_set:
    ld      (hl), dos_failed & $FF
    inc     hl
    ld      (hl), dos_failed / 256
    inc     hl
    djnz    di_set
    ret
di_other:                       ; another CP/M: leave it alone
    ld      hl, 0
    ld      (vectors), hl
    ret
dos_shutdown:
    ld      de, (vectors)
    ld      a, d
    or      e
    ret     z
    ld      hl, old_vectors
    ld      bc, 8
    ldir
    ret

; dos: BDOS function C with DE. Carry: a disk error.
dos:
    ld      (dos_sp), sp
    call    BDOS
    or      a
    ret
dos_failed:                     ; from inside BDOS, on its stack
    ld      sp, (dos_sp)
    ei
    ld      a, $FF
    scf
    ret

; dos_reset: forget what CP/M knows about the disk: it may have been swapped.
dos_reset:
    ld      c, F_RESET
    call    dos
    ld      a, (drive)
    ld      e, a
    ld      c, F_SELECT
    jr      dos

; file_open: HL = name, 11 characters.  file_make: a new file with that name.
; When they fail, A = 0: no such file (or no room for it), $FF: a disk error.
file_make:
    ld      c, F_MAKE
    jr      fo_name
file_open:
    ld      c, F_OPEN
fo_name:
    call    snd_finish
    push    bc
    ld      de, fcb
    xor     a
    ld      (de), a             ; the current drive
    inc     de
    ld      bc, 11
    ldir
    ld      b, 36 - 12
fo_zero:
    ld      (de), a
    inc     de
    djnz    fo_zero
    pop     bc
    call    on_fcb
    ret     c
    inc     a                   ; $FF: not there, or no room
    scf
    ret     z
    or      a
    ret
file_close:
    ld      c, F_CLOSE
on_fcb:
    ld      de, fcb
    jr      dos

; file_read, file_write: record HL to or from DE. When they fail, A = $FF: a disk
; error, anything else: past the end, or the disk is full.
file_write:
    ld      c, F_WRITE
    jr      fr_go
file_read:
    ld      c, F_READ
fr_go:
    ld      (fcb + 33), hl
    xor     a
    ld      (fcb + 35), a
    push    bc
    ld      c, F_DMA
    call    dos
    pop     bc
    call    on_fcb
    ret     c
    or      a                   ; not 0: past the end, or the disk is full
    ret     z
    scf
    ret
; file_size: HL = records in the open file.
file_size:
    ld      c, F_SIZE
    call    on_fcb
    ld      hl, (fcb + 33)
    ret

    SECTION bss
drive:      defs 1
vectors:    defs 2              ; where they are, 0 = not taken
old_vectors: defs 8
dos_sp:     defs 2
fcb:        defs 36
