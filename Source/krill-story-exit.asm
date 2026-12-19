!cpu 6510
!src "Build/KrillGame/early-labels.inc"
* = $0340
story_return
        lda #$7f
        sta $dc0d
        sta $dd0d
        bit $dc0d
        bit $dd0d
        lda #$ff
        sta $d019
        lda #$0b
        sta $d011
        lda #$30
        sta $01
        ldx #0
restore_primary
        lda $d000,x
        sta $c800,x
        lda $d100,x
        sta $c900,x
        lda $d200,x
        sta $ca00,x
        lda $d300,x
        sta $cb00,x
        lda $d400,x
        sta $0400,x
        lda $d500,x
        sta $0500,x
        inx
        bne restore_primary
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
story_return_end = *
!if * > $0400 { !error "Story return helper exceeds original sprite arrays" }
!fill $0400-*,0
