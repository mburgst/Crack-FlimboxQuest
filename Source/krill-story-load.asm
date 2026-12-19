; Temporary core in $0400 loads the story which overwrites $c800.
; Story IRQs are still disabled. No code runs in an area being replaced.
!cpu 6510
* = $0340
story_load
        php
        tsx
        stx old_sp
        lda #$30
        sta $01
        ldx #0
copy_story_core
        lda $d600,x
        sta $0400,x
        lda $d700,x
        sta $0500,x
        lda $d800,x
        sta $0600,x
        lda $d900,x
        sta $0700,x
        inx
        bne copy_story_core
        ldx #0
save_story_stack
        lda $0140,x
        sta $da00,x
        inx
        cpx #$c0
        bne save_story_stack
        lda #$35
        sta $01
        ldx #$ff
        txs
        ldx #<story_name
        ldy #>story_name
        jsr $0414
        bcs failed
        sei
        ldx old_sp
        txs
        lda #$30
        sta $01
        ldx #0
restore_story_stack
        lda $da00,x
        sta $0140,x
        inx
        cpx #$c0
        bne restore_story_stack
        lda #$35
        sta $01
        lda #$4c
        sta $104e
        lda #0
        sta $104f
        lda #2
        sta $1050
        sta $109f
        lda #3
        sta $11b7
        plp
        rts
failed
        inc $d020
        jmp failed
old_sp !byte 0
story_name !byte 70,78,0          ; FN = resource index13, original story.
story_load_end = *
!if * > $0400 { !error "Temporary story loader exceeds low-memory phase" }
!fill $0400-*,0
