!cpu 6510
!ifndef REGION_NTSC { REGION_NTSC = 0 }
!src "Build/KrillGame/trainer-labels.inc"
* = $0400
resource_load
        cpx #$12
!if REGION_NTSC {
        bne not_story
        jmp prepare_story
not_story
} else {
        bne not_story_pal
        jmp prepare_story
not_story_pal
}
        cpx #$10
        beq picture_resource
        txa
        cmp #$08
        bcc one_resource
        cmp #$11
        bcs extended_resource
        jmp io_error
extended_resource
        sec
        sbc #5
one_resource
        ldy #1
        bne load_resources
picture_resource
        lda #8
        ldy #4
load_resources
        sta current_file
        sty remaining_files
load_resource_loop
        lda current_file
        jsr io_load_index
        lda current_file
        cmp #14
        bne check_menu
        lda #16
        jsr io_load_index
        lda #21
        ldx fallback_mode
        beq install_game_driver
        lda #22
install_game_driver
        jsr io_load_index
        lda fallback_mode
        beq install_options_start
        lda $ba
        sta $777f
        lda #$fc                 ; KERNAL DDRA=$3f: preserve serial output bits.
        sta $16c6
        sta $1a9c
        sta $1db3
        sta $7df3
        sta $7f0b
        lda #$80
        sta $0314
        lda #$77
        sta $0315
install_options_start
        ldx #$e6
install_trainer_low
        lda $0608,x
        sta $01c0,x
        dex
        cpx #$ff
        bne install_trainer_low
        ldx #7
install_options
        lda $06f0,x
        sta trainer_options_runtime,x
        dex
        bpl install_options
        jsr trainer_initialize
check_menu
!if REGION_NTSC {
        lda current_file
        cmp #12
        bne next_resource
        lda #19
        jsr io_load_index
        lda #20
        jsr io_load_index
}
next_resource
        inc current_file
        dec remaining_files
        bne load_resource_loop
        rts
prepare_story
        lda #18
        jsr io_load_index
!if REGION_NTSC {
        lda #$c0
        sta $012e
}
        sei
        lda #0
        sta $d01a
        lda #$7f
        sta $dc0d
        sta $dd0d
        bit $dc0d
        bit $dd0d
        lda #$30
        sta $01
        ldx #0
copy_story_loader
        lda $dc00,x
        sta $0340,x
        inx
        cpx #$c0
        bne copy_story_loader
        lda #$35
        sta $01
        jmp $0340
current_file !byte 0
remaining_files !byte 0
fallback_mode !byte 0
!src "Source/krill-call.inc"
story_setup
        lda #$ff
        sta $dc02
        lda #0
        sta $dc03
        lda #$7f
        sta $dc00
        rts
early_end = *
!if * > $0600 { !error "Early Krill adapter overlaps trainer staging" }
!fill $0600-*,0
