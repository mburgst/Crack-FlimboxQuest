; Original-derived successor startup with a new trainer/docs frontend.
!cpu 6510
!src "Build/Bitfire/loader_acme.inc"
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
        lda #$37
        sta $00
        sta $01
        lda #$7f
        sta $dc0d
        sta $dd0d
        bit $dc0d
        bit $dd0d
        lda #0
        sta $d01a
        sta $d015
        sta $d020
        sta $d021
        lda #$0b
        sta $d011
        ldx #0
copy_resident
        lda resident_image,x
        sta $0400,x
        lda resident_image+$100,x
        sta $0500,x
        lda resident_image+$200,x
        sta $0600,x
        inx
        bne copy_resident
        jsr bitfire_install_
        sei
        lda #$35
        sta $01
        lda #15
        jsr bitfire_loadcomp_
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
        ; Keep the original selector's complete video/hardware setup, then
        ; enter the chosen branch instead of asking for a second selection.
        lda #$ef
        ldx $06f8
        beq selected
        lda #$d3
selected
        sta $6091
        ldx #$20
        txs
        jmp $6000
resident_image
!bin "Build/Ultimate/resident.prg",,2
!if * > $1000 { !error "Successor startup overlaps installer" }
!fill $1000-*,0
!bin "Build/Bitfire/installer.prg",,2
