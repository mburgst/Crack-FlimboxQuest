; New optional quick exit from the original animated story.
; Bitfire file18 loads this at$0200 AFTER resource12 loads, leaving the
; original active caller/return at$01d3..$01ec untouched.
; Patch originalstory$104e LDA$1079 to JMP$0200.
; Nonexit changes noX/Y/C/V and replays the original load/continuation.
; Exit reloads file17 (adapter only$0602..06ff), then file15(frontend).
!cpu 6510
* = $0200
story_poll
        lda $dc00
        and #2                  ; Joystick2 DOWN, original story's PRA latch7f.
        beq story_leave
        lda $dc01
        and #$80                ; RUN/STOP in row7, same original PRA latch7f.
        beq story_leave
        lda $1079               ; Replay original overwritten instruction.
        jmp $1051
story_leave
        sei
        cld
        ldx #$20
        txs
        lda #0
        sta $d01a
        sta $d015
        sta $d01c               ; Title's seven border sprites inherit hires.
                                ; Later story scenes leave multicolor bits set.
        sta $d418
        lda #$0b
        sta $d011
        lda #$7f
        sta $dc0d
        sta $dd0d
        bit $dc0d
        bit $dd0d
        lda #$ff
        sta $d019
        lda #$37
        sta $00
        lda #$35
        sta $01
        lda $dd00
        and #3                  ; Keep bank, clear IEC output-latch bits.
        sta $dd00
        lda #17
        jsr $04d9
        lda #15
        jsr $04d9
        jsr $2000
        sta $06f8
        ldx #7
story_copy_options
        lda $2003,x
        sta $06f0,x
        dex
        bpl story_copy_options
        ldx #$11
        jsr $0400
        lda #$ef
        ldx $06f8
        beq story_choice_ready
        lda #$d3
story_choice_ready
        sta $6091
        ldx #$20
        txs
        jmp $6000
; Replace the original selector's JSR$fda3 with this narrow CIA1 setup.
; KERNAL IOINIT also rewrites CIA2/IEC lines and would disturb Bitfire's
; installed drive protocol. The story uses VIC IRQs and needs the standard
; keyboard row/DDRs, not a fresh CIA2 initializer.
story_setup
        lda #$ff
        sta $dc02
        lda #0
        sta $dc03
        lda #$7f
        sta $dc00
        rts
story_exit_end = *
!if * > $02a7 { !error "Story return bridge overlaps original variables at$02a7" }
