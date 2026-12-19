; Shared early/late named-file call. Page-one working stack is temporary;
; original callers keep their original SP and all $0140..$01ff bytes.
; Input A=file index; trainer staging16 and indexes18+ are raw.
io_load_index
        clc
        adc #65
        sta io_filename+1
        php
        tsx
        stx io_old_sp
        lda $0101,x
        and #4
        sta io_old_i
        ldx #0
io_save_stack
        lda $0140,x
        sta $cc00,x
        inx
        cpx #$c0
        bne io_save_stack
        ldx #$4f
io_save_kernal_zp
        lda $90,x
        sta $ccc0,x
        dex
        bpl io_save_kernal_zp
        sei
        ldx #$ff
        txs
        lda io_old_i
        bne io_call_masked
        cli
io_call_masked
        ldx #<io_filename
        ldy #>io_filename
        lda io_filename+1
        cmp #65+16
        beq io_call_raw
        cmp #65+18
        bcs io_call_raw
        jsr $c814
        jmp io_call_done
io_call_raw
        jsr $c800
io_call_done
        bcs io_error
        sei
        ldx io_old_sp
        txs
        lda io_old_i
        bne io_restore_masked
        cli
io_restore_masked
        ldx #0
io_restore_stack
        lda $cc00,x
        sta $0140,x
        inx
        cpx #$c0
        bne io_restore_stack
        ldx #$4f
io_restore_kernal_zp
        lda $ccc0,x
        sta $90,x
        dex
        bpl io_restore_kernal_zp
        plp
        rts
io_error
        sei
        sta io_error_code
io_failed
        inc $d020
        jmp io_failed
io_old_sp !byte 0
io_old_i !byte 0
io_error_code !byte 0
io_filename !byte 70,65,0
