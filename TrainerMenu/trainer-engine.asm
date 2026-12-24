// In-game trainer keys of the Krill disks: F1 F3 F5 F7 C= SPACE toggle, RETURN word, left
// arrow world (up to NewMenu-r3: S and W instead of SPACE and RETURN).
// Independently derived from the protected original's decoded main program.
// Retired selector/unused low RAM plus spare late-loader tail; $0250 is game scratch.

.const TRAINER_BASE = $01c0
* = TRAINER_BASE
trainer_hook:
        php
        txa
        pha
        tya
        pha
        lda trainer_options_runtime+7
        beq trainer_resume_game // Master NO disables every key, including skip.
        lda $1e
        cmp trainer_previous_frame
        beq trainer_resume_game
        sta trainer_previous_frame
        jsr trainer_scan_keys
        ldy #5
trainer_toggle_loop:
        lda trainer_edge0
        cpy #4
        bcc trainer_key_selected
        lda trainer_edge7
        cpy #5
        bne trainer_key_selected
        lda trainer_edge7       // SPACE is in row 7 too (was S, row 1); same length
trainer_key_selected:
        and trainer_key_masks,y
        beq trainer_next_toggle
        lda trainer_options_runtime,y
        eor #1
        sta trainer_options_runtime,y
        inc trainer_dirty
trainer_next_toggle:
        dey
        bpl trainer_toggle_loop
        lda trainer_dirty
        beq trainer_skip_key
        jsr trainer_apply_patches
trainer_skip_key:
        lda trainer_edge7
        ora trainer_edge0       // RETURN is bit 1 of row 0, like left arrow in row 7.
        and #2
        beq trainer_resume_game
        lda $31
        ora $13
        ora $3b
        ora $15
        ora $30
        bne trainer_resume_game
        jmp trainer_word        // Same length as before: no address moves.
trainer_resume_game:
        pla
        tay
        pla
        tax
        plp
        lda $31
        beq trainer_resume_alive
        jmp $15cb
trainer_resume_alive:
        jmp $165c

// Six startup flags, zero-based starting world, master availability.
trainer_options_runtime:   .byte 0,0,0,0,0,0,0,0
trainer_previous7:         .byte 0
trainer_previous1:         .byte 0
trainer_previous0:         .byte 0
trainer_edge7:             .byte 0
trainer_edge1:             .byte 0
trainer_edge0:             .byte 0
trainer_dirty:             .byte 0
trainer_previous_frame:    .byte $ff
trainer_key_masks:         .byte $10,$20,$40,$08,$20,$10 // F1,F3,F5,F7,C=,SPACE
trainer_word:                    // RETURN: word only. Left arrow: word and world exit.
        jsr $2a2b
        lda trainer_edge7
        and #2
        beq trainer_resume_game
        jmp trainer_leave_world
.errorif * > TRAINER_BASE+$90, "Trainer low code overlaps original scratch $0250"
.fill TRAINER_BASE+$90-*, 0
        .byte $20
trainer_patch_lo:          .byte <$15d5,<$1c65,<$2284,<$229f,<$22a4,<$22a7,<$42ce,<$18e2,<$2519,<$2522
trainer_patch_hi:          .byte >$15d5,>$1c65,>$2284,>$229f,>$22a4,>$22a7,>$42ce,>$18e2,>$2519,>$2522
trainer_patch_off:         .byte $ce,$20,$2b,$8d,$8d,$8c,$29,$29,$8d,$0f
trainer_patch_on:          .byte $2c,$2c,$00,$2c,$2c,$2c,$a9,$a9,$2c,$01
trainer_patch_flag:        .byte 0,1,2,2,2,2,3,4,5,5
trainer_sanitize_master:
        ldx trainer_options_runtime+7
        bne trainer_sanitize_done
        ldy #6
        txa
trainer_clear_options:
        sta trainer_options_runtime,y
        dey
        bpl trainer_clear_options
trainer_sanitize_done:
        rts
trainer_row_values:        .byte $7f,$fd,$fe
trainer_ghost_mask:        .byte 0
trainer_leave_world:
        jsr $25de
        jmp trainer_resume_game
// $02a1 is the KERNAL RS-232 flag: anything but 0 there hangs serial loading
// in the fallback driver.
.errorif * > $02a1, "Trainer code reaches the KERNAL RS-232 flag"
.errorif * > TRAINER_BASE+$e7, "Trainer low data overlaps original game variables"
.fill TRAINER_BASE+$e7-*, 0
.label trainer_low_end = *
.pseudopc $7879 {
.label trainer_helper_start = *
trainer_initialize:
        jsr trainer_sanitize_master
        lda trainer_options_runtime+6
        cmp #7
        bcc trainer_start_valid
        lda #0
trainer_start_valid:
        sta $7984
        tax
        beq trainer_start_zero
        lda #0                  // Always reload a selected nonzero world.
        beq trainer_start_branch
trainer_start_zero:
        lda #$16
trainer_start_branch:
        sta $7982
trainer_apply_patches:
        php
        sei
        ldx #9
trainer_patch_loop:
        lda trainer_patch_lo,x
        sta trainer_patch_store+1
        lda trainer_patch_hi,x
        sta trainer_patch_store+2
        ldy trainer_patch_flag,x
        lda trainer_options_runtime,y
        beq trainer_patch_disabled
        lda trainer_patch_on,x
        jmp trainer_patch_store
trainer_patch_disabled:
        lda trainer_patch_off,x
trainer_patch_store:
        sta $ffff
        dex
        bpl trainer_patch_loop
        lda #0
        sta trainer_dirty
        ldx trainer_options_runtime+5
        beq trainer_patch_done
        sta $24f4
trainer_patch_done:
        plp
        rts
trainer_scan_keys:
        php
        sei
        lda #$ff
        sta $dc00
        lda $dc01               // Mask columns already grounded by a joystick.
        eor #$ff
        sta trainer_ghost_mask
        ldy #2
trainer_scan_row:
        lda trainer_row_values,y
        sta $dc00
        lda $dc01
        ora trainer_ghost_mask
        tax
        eor #$ff
        and trainer_previous7,y
        pha
        txa
        sta trainer_previous7,y
        pla
        sta trainer_edge7,y
        dey
        bpl trainer_scan_row     // FE,FD,7F restores the original row7 latch.
        plp
        rts
.label trainer_helper_end = *
.errorif * > $7900, "Trainer helper overlaps original game startup"
}
