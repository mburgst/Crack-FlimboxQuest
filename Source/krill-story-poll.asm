; Only the short poll/copy bridge lives below KERNAL's file tables at $0259.
!cpu 6510
* = $0200
story_poll
        lda $dc00
        and #2
        beq story_leave
        lda $dc01
        and #$80
        beq story_leave
        lda $1079
        jmp $1051
story_leave
        sei
        cld
        ldx #$20
        txs
        lda #0
        sta $d01a
        sta $d015
        sta $d01c               ; Do not leak story multicolor into title.
        sta $d418
        lda #$30
        sta $01
        ldx #0
copy_story_exit
        lda $db00,x
        sta $0340,x
        inx
        cpx #$c0
        bne copy_story_exit
        lda #$35
        sta $01
        jmp $0340
story_exit_end = *
story_keyboard_setup
        lda #$ff
        sta $dc02
        lda #0
        sta $dc03
        lda #$7f
        sta $dc00
        rts
!if * > $0259 { !error "Story poll overlaps KERNAL file tables" }
