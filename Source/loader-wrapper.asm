; Original-derived resource ABI. Utility loader by Bitbreaker/Bitfire.
; X is the original resource ID at both $0400 and the patched $7660.
!cpu 6510
!src "Build/Bitfire/loader_acme.inc"
* = $0400
        jmp resource_load
!bin "Build/Bitfire/resident.bin"

resource_load
        lda $00
        pha
        lda #$37
        sta $00
        txa
        cmp #$08
        bcc single
        cmp #$10
        beq picture
        cmp #$11
        bcc bad_resource
        cmp #$14
        bcs bad_resource
        sec
        sbc #$05
single
        ldy #$01
        bne start_load
picture
        lda #$08
        ldy #$04
start_load
        sta current_file
        sty remaining_files
load_one
        lda current_file
        jsr bitfire_loadcomp_
        lda current_file
        cmp #$0e
        bne no_game_state
        jsr transfer_bitfire_state
no_game_state
        inc current_file
        dec remaining_files
        bne load_one
        pla
        sta $00
        rts
bad_resource
        inc $d020
        jmp bad_resource
current_file !byte 0
remaining_files !byte 0
transfer_bitfire_state
!src "Source/bitfire-state-copy.asm"
        rts
resident_end = *
!if * > $0700 { !error "Resident and adapter exceed reserved pages" }
!fill $0700-*,0
