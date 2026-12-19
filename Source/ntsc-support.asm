; Regional timing support independently derived from the original game.
; Every raster/multiplex IRQ still executes at the native NTSC field rate.
; The existing pause checks carry a temporary bit7 on one field out of six.
; Bit0 remains the user's pause state. The HUD sees only cached bit0.
!cpu 6510
!ifndef NTSC_HIGH_ADDR { NTSC_HIGH_ADDR = $0300 }
* = NTSC_HIGH_ADDR
ntsc_high_start = *
ntsc_frame_gate
        sta $03                 ; Replay replaced original IRQ saves.
        stx $04
        lda $32
        and #1
        sta $32
        sta $1b65               ; Operand of the regional LDY #user_pause.
        ldx #$e6                ; Normal original INC $1e opcode.
        dec ntsc_main_phase     ; Never depend on the user enabling music.
        bpl ntsc_frame_ready
        lda #5
        sta ntsc_main_phase
        lda $32
        ora #$80                ; Original movement and timer gates pause.
        sta $32
        ldx #$24                ; BIT $1e: leave the logical phase unchanged.
ntsc_frame_ready
        stx $1c8a
        lda $03
        ldx $04
        rts

ntsc_main_music
        lda ntsc_main_phase
        cmp #5
        beq ntsc_main_held
        jmp $5506
ntsc_main_held
        rts

ntsc_ending_tick
        lda ntsc_main_phase     ; Main music was called earlier in this field.
        cmp #5                  ; Reset-to5 marks its deliberately held tick.
        beq ntsc_ending_held
        lda #0
        sta $59
ntsc_ending_held
        rts
ntsc_high_end = *
!if * > NTSC_HIGH_ADDR+$40 { !error "Regional helper overlaps original sprite arrays" }
!fill NTSC_HIGH_ADDR+$40-*,0

!pseudopc $0121 {
ntsc_low_start = *
ntsc_title_music
        dec ntsc_title_phase
        bpl ntsc_title_play
        lda #5
        sta ntsc_title_phase
        rts
ntsc_title_play
ntsc_title_music_jump
        jmp $b000               ; Story resource setup selects $c000 instead.

ntsc_death_gate
        bit $32
        bmi ntsc_death_held
        lda $3a
        beq ntsc_death_held
        rts                     ; Continue with the original DEC $3a.
ntsc_death_held
        pla                     ; Discard this helper's JSR return only.
        pla
        jmp $175e               ; Retain sprite output, omit a death-state tick.

ntsc_title_phase !byte 5
ntsc_main_phase !byte 5
ntsc_low_end = *
!if * > $0140 { !error "Regional helper overlaps original initialization tables" }
}
