; Same 13 installed-state bytes as bitfire-state-copy.asm, for the NTSC
; startup adapter that also needs space for regional helper installation.
; The two independently linked residents have the same relative layout.
        ldx #12
compact_transfer_loop
        ldy compact_transfer_offsets,x
        lda $0403,y
        sta $7663,y
        dex
        bpl compact_transfer_loop
        jmp compact_transfer_done
compact_transfer_offsets
        !byte $00,$5e,$5f,$60,$85,$86,$87,$6b,$6c,$6d,$79,$7a,$54
compact_transfer_done
