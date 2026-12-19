; Original resource ABI plus successor-only frontend/trainer installation.
!cpu 6510
!ifndef REGION_NTSC { REGION_NTSC = 0 }
!src "Build/Bitfire/loader_acme.inc"
!src "Build/Ultimate/trainer-labels.inc"
!if REGION_NTSC { !src "Build/Ultimate/ntsc-labels.inc" }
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
        bne check_story
        jsr transfer_bitfire_state
        lda #16
        jsr bitfire_loadcomp_
        ldx #7
install_options
        lda $06f0,x
        sta trainer_options_runtime,x
        dex
        bpl install_options
        jsr trainer_initialize
        jmp no_game_state
check_story
        cmp #$0d
!if REGION_NTSC {
        bne check_regional_menu
} else {
        bne no_game_state
}
        lda #18
        jsr bitfire_loadcomp_
        lda #$4c
        sta $104e
        lda #$00
        sta $104f
        lda #$02
        sta $1050
        lda #$02
        sta $109f
        lda #$03
        sta $11b7
!if REGION_NTSC {
        lda #$c0
        sta ntsc_title_music_jump+2
        jmp no_game_state
check_regional_menu
        cmp #$0c
        bne no_game_state
        lda #19
        jsr bitfire_loadraw_
        lda #20
        jsr bitfire_loadraw_
}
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
!if REGION_NTSC {
!src "Source/bitfire-state-copy-compact.asm"
} else {
!src "Source/bitfire-state-copy.asm"
}
        rts
resident_end = *
!if * > $06f0 { !error "Successor resident overlaps staged trainer options" }
!fill $06f0-*,0
staged_options !fill 9,0
!fill $0700-*,0
