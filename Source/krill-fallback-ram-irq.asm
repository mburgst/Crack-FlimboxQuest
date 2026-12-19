; Only installed while a KERNAL fallback call is active. Original SID state
; occupies $80..$f2, overlapping KERNAL workspace. Give each side its own copy.
!cpu 6510
* = $77ca
fallback_ram_irq
        sta saved_a
        stx saved_x
        sty saved_y
        ldx #$7f
swap_to_game
        lda $80,x
        sta $cf40,x
        lda $cec0,x
        sta $80,x
        dex
        bpl swap_to_game
        lda fallback_real_vector
        sta $fffe
        lda fallback_real_vector+1
        sta $ffff
        lda #>irq_finished
        pha
        lda #<irq_finished
        pha
        php
        lda saved_a
        ldx saved_x
        ldy saved_y
        jmp (fallback_real_vector)
irq_finished
        pha
        txa
        pha
        tya
        pha
        ldx #$7f
swap_to_kernal
        lda $80,x
        sta $cec0,x
        lda $cf40,x
        sta $80,x
        dex
        bpl swap_to_kernal
        lda $fffe
        sta fallback_real_vector
        lda $ffff
        sta fallback_real_vector+1
        lda #<fallback_ram_irq
        sta $fffe
        lda #>fallback_ram_irq
        sta $ffff
        pla
        tay
        pla
        tax
        pla
        rti
fallback_real_vector !word 0
saved_a !byte 0
saved_x !byte 0
saved_y !byte 0
fallback_ram_irq_end = *
!if * > $786f { !error "Fallback IRQ isolation exceeds allocation" }
