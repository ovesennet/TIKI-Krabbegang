; TIKI-100 hardware and Krabbegang memory layout (docs/TECHNICAL.md).
PORT_KBD        equ $00
PORT_MODE       equ $0C
PORT_PALETTE    equ $14
PORT_PSG_REG    equ $16
PORT_PSG_DATA   equ $17
PORT_SYSTEM     equ $1C         ; bit 3 maps video RAM over $0000-$7FFF
PSG_SCROLL      equ 14          ; AY port A = vertical scroll latch
SYS_COPY        equ $FFC8       ; firmware shadow of PORT_SYSTEM
MODE_COPY       equ $F04D       ; firmware shadow of PORT_MODE
BLINK_HOOK      equ $F057       ; firmware cursor-blink callback
VEC_CTC3        equ $FF16       ; IM 2 vector of the system tick (plat/timer.asm)

MASK            equ $4000       ; 1 bpp ground mask, 32 bytes a line, 512 lines
KERNEL          equ $8000       ; code_high: runs while video RAM is mapped
STAGE           equ $9000       ; compose buffer: up to 10 + 22 + 11 rows of 32 bytes
STRIP           equ $9500       ; STRIP_H lines about to come into view; so low a box
STRIP_H         equ 4           ; leaves these last rows of the stage alone
NMASK           equ $9700       ; page: byte -> $0F/$F0 where its nibbles are 0
SPRITES         equ $9800       ; 40 bytes a frame, 6 frames a page
MAP             equ $A800       ; 32 x 64 cells; bit 7 = changed, use the mask
TILES           equ $B000       ; 128 x 32 bytes
BSS             equ $C000
STACK_TOP       equ $CBFE       ; inside the CCP, reloaded by the warm boot

NCRAB           equ 32          ; crabs out at once
CRAB_W          equ 4           ; bytes
CRAB_H          equ 10          ; lines
VIEW_H          equ 208
BIAS            equ 16          ; view lines are kept as line + BIAS in a byte
BOX_W           equ 24          ; largest compose box from its first tile on, bytes:
                                ; 4 + 24 + 4 = a stage row
BOX_H           equ 16          ; ... and lines, when boxes are put together. One
                                ; crab's own may be 22: fast forward draws every
                                ; second step, and a falling crab moves 12 lines
MARGIN_Y        equ 10          ; stage rows above the box, so crabs need no clipping
MARGIN_X        equ 4           ; stage bytes left of the box
STEP_TICKS      equ 8           ; 128 ms a game step
PLANK_TOP       equ $33         ; driftwood on even lines ...
PLANK_LOW       equ $BB         ; ... and on odd ones
CUR_W           equ 6           ; the cursor: bytes
CUR_H           equ 12          ; ... and lines
CUR_MAX_X       equ 122
CUR_MAX_Y       equ 500
CUR_HIDDEN      equ 240         ; cur_v when it is outside the view

; crab states
ST_NONE         equ 0
ST_WALK         equ 1
ST_FALL         equ 2
ST_STOP         equ 3
ST_DIG          equ 4
ST_BUILD        equ 5
ST_SHRUG        equ 6           ; out of planks
ST_CLIMB        equ 7
ST_BORE         equ 8           ; straight ahead
ST_MINE         equ 9           ; down and ahead
ST_SPLAT        equ 10          ; from here on: past helping
ST_HOME         equ 11          ; on its way in
ST_BURST        equ 12
ST_DROWN        equ 13

; sprite frames (tools\make-data.py); right, then left where they differ
FR_FALL         equ 4
FR_STOP         equ 6
FR_DIG          equ 8
FR_BUILD        equ 10
FR_SHRUG        equ 14
FR_SPLAT        equ 15
FR_HOME         equ 18
FR_CLIMB        equ 21
FR_GLIDE        equ 25
FR_BORE         equ 27
FR_MINE         equ 31
FR_BURST        equ 35
FR_DROWN        equ 38
FR_WALK_C       equ 41          ; shell colours: climber, glider, both
FR_FALL_C       equ 45
FR_WALK_G       equ 47
FR_WALK_CG      equ 51
FR_EMPTY        equ 59          ; a frame with nothing in it
FR_OWN          equ 60          ; one for each crab: its picture with a countdown

; a tile's flags
TF_SOLID        equ 1
TF_STEEL        equ 2
TF_ONLY_L       equ 4           ; may only be dug going left
TF_ONLY_R       equ 8
TF_WATER        equ 16
TF_TRAP         equ 32

; pages between the levels (gfx\page.asm)
PAPER           equ $CC         ; black
SLOW            equ 128         ; with an actor's frame
STILL           equ 64
STARS_FEW       equ 14
STARS_ALL       equ 30

FUSE            equ 40          ; steps from Pop to the burst
GLIDE_AFTER     equ 12          ; lines fallen before the sail opens
LEVEL_RECS      equ 17          ; 128-byte records of a level in LEVELS.DAT
MAX_LEVELS      equ 40

SK_CLIMB        equ 0           ; (0-2 are also bits in a crab's byte 13)
SK_GLIDE        equ 1
SK_POP          equ 2
SK_STOP         equ 3           ; skill numbers: key 1-8 less one
SK_BUILD        equ 4
SK_BORE         equ 5
SK_MINE         equ 6
SK_DIG          equ 7
