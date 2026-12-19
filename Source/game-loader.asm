; Reuse the original in-game loader's reserved $7660..$78ff memory.
; Main game's screen RAM at $0400 remains available after startup.
!cpu 6510
!src "Build/BitfireGame/loader_acme.inc"
* = $7660
        jmp game_resource_load
!bin "Build/BitfireGame/resident.bin"
game_resource_load
        lda $00
        pha
        lda #$37
        sta $00
        lda $dd00
        and #$03
        sta $dd00
        txa
        jsr bitfire_loadcomp_
        pla
        sta $00
        rts
game_resident_end = *
!if * > $7900 { !error "In-game loader exceeds original reserved region" }
!fill $7900-*,0
