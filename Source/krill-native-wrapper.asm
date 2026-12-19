; Loaded afresh at $ca00, before the original resource at $7a80..$c7ff.
!cpu 6510
* = $ca00
        txa
        clc
        adc #65
        sta filename+1
        php
        sei
        tsx
        stx old_sp
        lda $0101,x
        and #4
        sta old_i
        ldx #0
save_stack
        lda $0140,x
        sta $ce00,x
        inx
        cpx #$c0
        bne save_stack
        sei
        ldx #$ff
        txs
        lda old_i
        bne call_masked
        cli
call_masked
        ldx #<filename
        ldy #>filename
        jsr $7663
        bcs failed
        sei
        ldx old_sp
        txs
restore_masked
        ldx #0
restore_stack
        lda $ce00,x
        sta $0140,x
        inx
        cpx #$c0
        bne restore_stack
        plp
        rts
failed
        sei
        sta error_code
error_loop
        inc $d020
        jmp error_loop
old_sp !byte 0
old_i !byte 0
error_code !byte 0
filename !byte 70,65,0
wrapper_end = *
!if * > $cb00 { !error "Temporary wrapper exceeds page" }
