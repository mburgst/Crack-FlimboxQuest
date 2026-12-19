; KERNAL $0314 entry has A/X/Y on the stack, followed by the hardware frame.
; Dispatch a genuine VIC source through the original RAM IRQ vector while
; keeping the ROM mapping needed by the interrupted KERNAL I/O routine.
!cpu 6510
!ifndef KRILL_IRQ_BASE { KRILL_IRQ_BASE = $cb80 }
* = KRILL_IRQ_BASE
krill_kernal_irq
        lda $d019
        and $d01a
        and #1
        beq krill_other_irq
        pla
        sta krill_irq_y
        pla
        sta krill_irq_x
        pla
        sta krill_irq_a
        lda $01
        sta krill_irq_bank
        lda #$35
        sta $01
        lda #>krill_irq_return
        pha
        lda #<krill_irq_return
        pha
        php
        lda krill_irq_a
        ldx krill_irq_x
        ldy krill_irq_y
        jmp ($fffe)
krill_irq_return
        pha
        lda krill_irq_bank
        sta $01
        pla
        rti
krill_other_irq
        bit $dc0d
        bit $dd0d
        pla
        tay
        pla
        tax
        pla
        rti
krill_irq_a !byte 0
krill_irq_x !byte 0
krill_irq_y !byte 0
krill_irq_bank !byte 0
krill_irq_end = *
!if * > KRILL_IRQ_BASE+$50 { !error "Krill IRQ bridge exceeds allocation" }
