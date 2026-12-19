!cpu 6510
!src "Build/KrillGame/early-labels.inc"
* = $0801
        !word basic_end,2026
        !byte $9e
        !text "2061"
        !byte 0
basic_end !word 0
start
        sei
        cld
        ldx #$ff
        txs
        lda #$2f
        sta $00
        lda #$37
        sta $01
        lda #$7f
        sta $dc0d
        sta $dd0d
        bit $dc0d
        bit $dd0d
        lda #0
        sta $d01a
        sta $d015
        sta $d01c
        sta $d020
        sta $d021
        lda #$0b
        sta $d011
        lda #$30
        sta $01
        ldx #0
copy_shadow
!for page,0,12 {
        lda shadow_image+page*$100,x
        sta $d000+page*$100,x
}
        inx
        bne copy_shadow
        ldx #0
copy_primary
!for page,0,3 {
        lda $d000+page*$100,x
        sta $c800+page*$100,x
}
!for page,0,1 {
        lda $d400+page*$100,x
        sta $0400+page*$100,x
}
        inx
        bne copy_primary
        lda #$37
        sta $01
select_io
        lda #$ff
        sta $dc02
        lda #0
        sta $dc03
        lda #$7f
        sta $dc00
        lda $dc01
        and #$10                 ; Hold SPACE to select ordinary KERNAL I/O.
        bne install_native
        lda #$3f
        sta $dd02
        lda #$fb
        ldx #0
        sec
        bcs installed
install_native
        jsr $1000
        bcc installed
        cmp #$fb
        beq installed
        cmp #$fc
        beq installed
failed
        inc $d020
        jmp failed
installed
        sei
        sta install_status
        stx install_drive_type
        sta fallback_mode
        lda #$30
        sta $01
        lda install_status
        sta $d400+(fallback_mode-$0400)
        ldx #0
save_installed_primary
!for page,0,3 {
        lda $c800+page*$100,x
        sta $d000+page*$100,x
}
        inx
        bne save_installed_primary
        lda #$35
        sta $01
        lda #$80
        sta $0314
        lda #$cb
        sta $0315
        lda #15
        jsr io_load_index
        jsr $2000
        sta $06f8
        ldx #7
copy_options
        lda $2003,x
        sta $06f0,x
        dex
        bpl copy_options
        ldx #$11
        jsr $0400
        lda #$ef
        ldx $06f8
        beq selected
        lda #$d3
selected
        sta $6091
        ldx #$20
        txs
        jmp $6000
install_status !byte 0
install_drive_type !byte 0
!if * > $1000 { !error "Krill startup overlaps installer" }
!fill $1000-*,0
!bin "Build/KrillPrimary/install-c64.prg",,2
!if * > $2c00 { !error "Krill installer exceeds bootstrap allocation" }
!fill $2c00-*,0
shadow_image
!bin "Build/KrillGame/shadow-image.bin"
