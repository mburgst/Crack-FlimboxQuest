; Same original-derived regional gates, with $0314 left as a ROM IRQ vector.
; $fd is private regional phase state, outside Krill's $e0..$f2 allocation.
!cpu 6510
ntsc_main_phase = $fd
* = $0300
ntsc_high_start = *
ntsc_main_music
        lda ntsc_main_phase
        cmp #5
        beq ntsc_ending_held
        jmp $5506
ntsc_ending_tick
        lda ntsc_main_phase
        cmp #5
        beq ntsc_ending_held
        lda #0
        sta $59
ntsc_ending_held
ntsc_main_held
        rts
!if * != $0314 { !error "Regional IRQ vector alignment" }
        !word $cb80
ntsc_frame_gate
        sta $03
        stx $04
        lda $32
        and #1
        sta $32
        sta $1b65
        ldx #$e6
        dec ntsc_main_phase
        bpl ntsc_frame_ready
        lda #5
        sta ntsc_main_phase
        lda $32
        ora #$80
        sta $32
        ldx #$24
ntsc_frame_ready
        stx $1c8a
        lda $03
        ldx $04
        rts
ntsc_high_end = *
!if * > $0340 { !error "Regional helper overlaps original sprite arrays" }
!fill $0340-*,0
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
        jmp $b000
ntsc_death_gate
        bit $32
        bmi ntsc_death_held
        lda $3a
        beq ntsc_death_held
        rts
ntsc_death_held
        pla
        pla
        jmp $175e
ntsc_title_phase !byte 5
ntsc_low_end = *
!if * > $0140 { !error "Regional helper overlaps original initialization tables" }
}
