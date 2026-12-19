; Copy installed hardware/NTSC parameters after resource13 loading.
; Early resident and late resident are independently relocated source builds.
; Do not copy the transient bitfire_ntsc3 opcode (may currently be RTS=$60).
    lda $0403
    sta $7663
    lda $0461
    sta $76c1
    lda $0462
    sta $76c2
    lda $0463
    sta $76c3
    lda $0488
    sta $76e8
    lda $0489
    sta $76e9
    lda $048a
    sta $76ea
    lda $046e
    sta $76ce
    lda $046f
    sta $76cf
    lda $0470
    sta $76d0
    lda $047c
    sta $76dc
    lda $047d
    sta $76dd
    lda $0457
    sta $76b7
