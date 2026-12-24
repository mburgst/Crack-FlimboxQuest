// Flimbo's Quest frontend with the shared TrainerMenuKit menu.
// Same ABI as Source/trainer-menu.asm, so boot and story return are unchanged:
//   JSR $2000 -> A=0 game, A=1 original story
//   $2003..$2008 trainer flags, $2009 start world 0-6, $200a master
// The menu screen is built once while blanked; only changed lines are
// redrawn afterwards. The guide pages are drawn while blanked as well.

.const FRONT_SCREEN = $cc00
.encoding "ascii"
.macro Line(text) {             // one zero-terminated line of text
        .text text
        .byte 0
}
#import "trainer-menu-symbols.asm"
* = $2000
        jmp menu_entry
trainer_options:
        .byte 0,0,0,0,0,0,0
trainer_master:            .byte 0
.errorif * > TM_BASE, "ABI header overlaps the menu"
.fill TM_BASE-*, 0
.import binary "trainer-menu.bin"
.errorif * != TM_END, "menu binary size does not match its symbols"

menu_entry:
        php
        sei
        cld
        lda $01
        sta saved_mapping
        lda $dd00
        and #3
        sta saved_bank
        lda $dc02
        sta saved_ddra
        lda $dc03
        sta saved_ddrb
        jsr TM_COLD
menu_result:
        cmp #TM_RET_DOCS
        bne leave_menu
        jsr show_docs
        jsr TM_RESUME
        jmp menu_result
leave_menu:
        sta chosen_action
        lda #$0b
        sta $d011
        lda #$ff
        sta $dc01
        lda saved_ddrb
        sta $dc03
        lda saved_ddra
        sta $dc02
        lda saved_bank
        sta $dd00
        lda saved_mapping
        sta $01
        plp
        lda chosen_action
        rts

// ---------------------------------------------------------------- guide
.const DOC_TITLE = 1
.const DOC_TEXT = 15
.const DOC_HEAD = 3
.const DOC_LINE = 6
.const DOC_FOOT = 12
.const page_digit = 6            // columns of the two digits in page_hint
.const page_total = 11
.const doc_page_count = 8        // pages in game-docs.asm

show_docs:
        ldx #5
save_zp:
        lda $f9,x
        sta saved_zp,x
        dex
        bpl save_zp
        lda #$35
        sta $01
        lda #0
        sta $d015
        sta $d01a
        sta $d020
        sta $d021
        sta doc_page
        lda $dd00
        and #$fc                 // VIC bank 3 ($c000), charset copy at $c000
        sta $dd00
        lda #((FRONT_SCREEN-$c000)/$400)*$10
        sta $d018
        lda #$08
        sta $d016
        jsr wait_release
draw_doc_page:
        jsr wait_frame
        lda #$0b
        sta $d011
        jsr clear_screen
        ldx #0
        lda #DOC_LINE
        jsr rule_line
        ldx #22
        lda #DOC_LINE
        jsr rule_line
        lda #<docs_title
        sta $fb
        lda #>docs_title
        sta $fc
        ldx #1
        lda #DOC_TITLE
        jsr print_line
        lda #<docs_navigation
        sta $fb
        lda #>docs_navigation
        sta $fc
        ldx #23
        lda #DOC_FOOT
        jsr print_line
        lda #<page_hint
        sta $fb
        lda #>page_hint
        sta $fc
        ldx #24
        lda #DOC_FOOT
        jsr print_line
        lda doc_page
        clc
        adc #49
        sta FRONT_SCREEN+24*40+page_digit
        lda #doc_page_count+48
        sta FRONT_SCREEN+24*40+page_total
        ldx doc_page
        lda doc_pages_lo,x
        sta $fb
        lda doc_pages_hi,x
        sta $fc
        lda #3
        sta doc_row
        lda #DOC_HEAD            // first line of each page is its heading
        sta doc_color
draw_doc_line:
        ldx doc_row
        lda doc_color
        jsr print_line
        lda #DOC_TEXT
        sta doc_color
        iny
        tya
        clc
        adc $fb
        sta $fb
        bcc doc_pointer_ready
        inc $fc
doc_pointer_ready:
        inc doc_row
        lda doc_row
        cmp #22
        bne draw_doc_line
        jsr wait_frame
        lda #$1b
        sta $d011
doc_wait:
        jsr wait_event
        cmp #8
        beq docs_done
        cmp #1
        beq previous_page
        cmp #3
        beq previous_page
        cmp #2
        beq next_page
        cmp #4
        beq next_page
        cmp #6
        beq next_page
        cmp #5
        beq docs_done
        jmp doc_wait
previous_page:
        dec doc_page
        bpl to_draw
        lda #doc_page_count-1
        sta doc_page
to_draw:
        jmp draw_doc_page
next_page:
        inc doc_page
        lda doc_page
        cmp #doc_page_count
        bcc to_draw
        lda #0
        sta doc_page
        beq to_draw
docs_done:
        jsr wait_frame
        lda #$0b
        sta $d011
        ldx #5
restore_zp:
        lda saved_zp,x
        sta $f9,x
        dex
        bpl restore_zp
        rts

wait_frame:
        lda $d011
        bpl wait_frame
wait_frame_top:
        lda $d011
        bmi wait_frame_top
        rts

clear_screen:
        ldx #0
clear_loop:
        lda #32
        sta FRONT_SCREEN,x
        sta FRONT_SCREEN+$100,x
        sta FRONT_SCREEN+$200,x
        sta FRONT_SCREEN+$2e8,x
        inx
        bne clear_loop
        rts

// X=row, A=colour: horizontal rule
rule_line:
        pha
        lda rows_lo,x
        sta $fd
        sta $f9
        lda rows_hi,x
        sta $fe
        clc
        adc #>($d800-FRONT_SCREEN)
        sta $fa
        pla
        ldy #39
rule_loop:
        sta ($f9),y
        pha
        lda #$40
        sta ($fd),y
        pla
        dey
        bpl rule_loop
        rts

// X=row, A=colour, ($fb)=zero-terminated ASCII text. Y=length on return.
print_line:
        sta line_color
        lda rows_lo,x
        sta $fd
        sta $f9
        lda rows_hi,x
        sta $fe
        clc
        adc #>($d800-FRONT_SCREEN)
        sta $fa
        ldy #0
print_character:
        lda ($fb),y
        beq line_done
        cmp #97
        bcc not_lowercase
        cmp #123
        bcs not_lowercase
        and #$df
not_lowercase:
        cmp #64
        bcc screen_code_ready
        and #63
screen_code_ready:
        sta ($fd),y
        lda line_color
        sta ($f9),y
        iny
        cpy #40
        bne print_character
line_done:
        rts

// Event codes: 1 up, 2 down, 3 left, 4 right, 5 fire/RETURN, 6 SPACE,
// 8 D, RUN/STOP or left arrow (same guide controls in every crack).
wait_release:
        jsr scan_input
        bne wait_release
        rts
wait_event:
        jsr scan_input
        beq wait_event
        sta saved_event
        jsr wait_release
        lda saved_event
        rts
scan_input:
        lda #0
        sta $dc02
        sta $dc03
        lda #$ff
        sta $dc00
        sta $dc01
        lda $dc00
        and #31
        cmp #31
        beq scan_keyboard
        tax
        and #1
        beq input_up
        txa
        and #2
        beq input_down
        txa
        and #4
        beq input_left
        txa
        and #8
        beq input_right
        lda #5
        rts
input_up:
        lda #1
        rts
input_down:
        lda #2
        rts
input_left:
        lda #3
        rts
input_right:
        lda #4
        rts
scan_keyboard:
        lda #$ff
        sta $dc02
        lda #0
        sta shift_pressed
        lda #$fd
        sta $dc00
        lda $dc01
        and #$80
        beq shift_found
        lda #$bf
        sta $dc00
        lda $dc01
        and #$10
        bne shift_ready
shift_found:
        inc shift_pressed
shift_ready:
        lda #$fe
        sta $dc00
        lda $dc01
        and #2
        beq input_fire
        lda #$7f
        sta $dc00
        lda $dc01
        tax
        and #$10
        beq input_space
        txa
        and #$82                // RUN/STOP, left arrow
        cmp #$82
        bne input_docs
        lda #$fb
        sta $dc00
        lda $dc01
        and #4
        beq input_docs
        lda #$fe
        sta $dc00
        lda $dc01
        and #4
        bne scan_cursor_down
        lda shift_pressed
        beq input_right
        bne input_left
scan_cursor_down:
        lda $dc01
        and #$80
        bne no_input
        lda shift_pressed
        bne input_up
        beq input_down
no_input:
        lda #0
        rts
input_fire:
        lda #5
        rts
input_docs:
        lda #8
        rts
input_space:
        lda #6
        rts

rows_lo:
        .fill 25, <(FRONT_SCREEN+i*40)
rows_hi:
        .fill 25, >(FRONT_SCREEN+i*40)
docs_title:                Line("       FLIMBO'S QUEST GAME GUIDE")
docs_navigation:           Line(" LEFT/RIGHT PAGE  SPACE NEXT  FIRE MENU")
page_hint:                 Line(" PAGE 1 OF 8")
saved_mapping:             .byte 0
saved_bank:                .byte 0
saved_ddra:                .byte 0
saved_ddrb:                .byte 0
chosen_action:             .byte 0
saved_event:               .byte 0
shift_pressed:             .byte 0
doc_page:                  .byte 0
doc_row:                   .byte 0
doc_color:                 .byte 0
line_color:                .byte 0
saved_zp:                  .fill 6, 0

#import "game-docs.asm"
.label menu_end = *
.errorif * > $4000, "Trainer frontend exceeds the original $2000-$3fff allocation"
