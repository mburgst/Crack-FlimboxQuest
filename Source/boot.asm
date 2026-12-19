; New startup: the original's encrypted/protected installer is omitted.
; Original game and story menu is loaded unchanged as Bitfire file 12.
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
        ldx #$11
        jsr $0400
        ldx #$20
        txs
        jmp $6000
resident_image
!bin "Build/Game/resident.prg",,2
!if * > $1000 { !error "Startup overlaps installer" }
!fill $1000-*,0
!bin "Build/Bitfire/installer.prg",,2
