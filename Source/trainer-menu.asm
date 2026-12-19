; Original frontend written for this original-derived conversion.
; Load/JSR $2000 after installing Bitfire, before loading game/story resources.
; Options ABI: $2003..$2008 flags,$2009 world,$200a master availability.
; Returns A=0 for game or A=1 for original story. D opens included game guide.
; All options default off. No game code or trainer implementation is borrowed.
!cpu 6510
!ifndef FRONT_SCREEN { FRONT_SCREEN = $c800 }
* = $2000
        jmp menu_entry
trainer_options
        !byte 0,0,0,0,0,0,0
trainer_master !byte 0

!macro line .row,.text {
        ldx #.row
        lda #<.text
        sta $fb
        lda #>.text
        sta $fc
        jsr print_line
}

menu_entry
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
        lda #$33
        sta $01
        ldx #0
copy_charset
        lda $d000,x
        sta $c000,x
        lda $d100,x
        sta $c100,x
        lda $d200,x
        sta $c200,x
        lda $d300,x
        sta $c300,x
        lda $d400,x
        sta $c400,x
        lda $d500,x
        sta $c500,x
        lda $d600,x
        sta $c600,x
        lda $d700,x
        sta $c700,x
        inx
        bne copy_charset
        lda #$35
        sta $01
        lda #0
        sta $dd00
        sta $d015
        sta $d020
        sta $d021
        sta $d01a
        sta $dc02
        sta $dc03
        lda #$ff
        sta $dc01
        lda #((FRONT_SCREEN-$c000)/$400)*$10
        sta $d018
        lda #$08
        sta $d016
        lda #$1b
        sta $d011
        lda #0
        sta selected_option
        jmp wizard_master_prompt
wizard_master_prompt
        lda #0
        sta wizard_answer
        jsr clear_screen
        +line 1,title
        +line 6,master_question
        +line 19,question_keys
        +line 21,master_explanation
        jsr draw_answer
wizard_master_wait
        jsr wait_event
        jsr question_event
        bcc wizard_master_wait
        lda wizard_answer
        sta trainer_master
        bne wizard_begin_options
        jsr clear_options
        jmp redraw_menu
wizard_begin_options
        lda #0
        sta wizard_question_index
wizard_option_prompt
        jsr clear_screen
        +line 1,title
        ldx wizard_question_index
        lda option_names_lo,x
        sta $fb
        lda option_names_hi,x
        sta $fc
        ldx #6
        jsr print_line
        +line 8,active_question
        +line 19,question_keys
        +line 21,hotkeys_explanation
        ldx wizard_question_index
        lda trainer_options,x
        sta wizard_answer
        jsr draw_answer
wizard_option_wait
        jsr wait_event
        jsr question_event
        bcc wizard_option_wait
        ldx wizard_question_index
        lda wizard_answer
        sta trainer_options,x
        inc wizard_question_index
        lda wizard_question_index
        cmp #6
        bcc wizard_option_prompt
        lda #0
        sta selected_option
        jmp redraw_menu
question_event
        cmp #9
        beq question_yes
        cmp #10
        beq question_no
        cmp #5
        beq question_commit
        cmp #3
        beq question_choose_no
        cmp #4
        beq question_choose_yes
        cmp #1
        beq question_toggle
        cmp #2
        bne question_ignore
question_toggle
        lda wizard_answer
        eor #1
        jmp question_changed
question_choose_no
        lda #0
        beq question_changed
question_choose_yes
        lda #1
question_changed
        sta wizard_answer
        jsr draw_answer
question_ignore
        clc
        rts
question_yes
        lda #1
        bne question_direct
question_no
        lda #0
question_direct
        sta wizard_answer
question_commit
        sec
        rts
draw_answer
        lda wizard_answer
        beq draw_answer_no
        +line 12,answer_yes
        rts
draw_answer_no
        +line 12,answer_no
        rts
clear_options
        ldx #6
        lda #0
clear_option_loop
        sta trainer_options,x
        dex
        bpl clear_option_loop
        rts
redraw_menu
        jsr clear_screen
        +line 0,frame
        +line 1,title
        +line 2,subtitle
        +line 6,columns
        +line 15,skip_hint
        +line 16,navigate_hint
        +line 17,change_hint
        +line 19,start_hint
        +line 20,story_hint
        +line 21,docs_hint
        +line 23,defaults_hint
        +line 24,frame
        jsr draw_options
menu_wait
        jsr wait_event
        cmp #6
        bne not_start_shortcut
        jmp choose_game
not_start_shortcut
        cmp #7
        bne not_story_shortcut
        jmp choose_story
not_story_shortcut
        cmp #8
        bne not_docs_shortcut
        jmp choose_docs
not_docs_shortcut
        cmp #9
        bne not_yes_shortcut
        jmp menu_master_yes
not_yes_shortcut
        cmp #10
        bne not_no_shortcut
        jmp menu_master_no
not_no_shortcut
        cmp #16
        bcc navigation
        sec
        sbc #16
        clc
        adc #1
        sta selected_option
        jsr increment_option
        jmp options_changed
navigation
        cmp #1
        beq select_previous
        cmp #2
        beq select_next
        cmp #3
        beq decrement_option
        cmp #4
        beq increment_selected
        cmp #5
        beq activate_selected
        jmp menu_wait
select_previous
        dec selected_option
        bpl options_changed
        lda #10
        sta selected_option
        bne options_changed
select_next
        inc selected_option
        lda selected_option
        cmp #11
        bcc options_changed
        lda #0
        sta selected_option
        beq options_changed
decrement_option
        ldx selected_option
        beq increment_selected
        cpx #8
        bcs ignore_option_change
        lda trainer_master
        beq ignore_option_change
        cpx #7
        bne increment_selected
        dex
        dec trainer_options,x
        bpl options_changed
        lda #6
        sta trainer_options,x
        bne options_changed
increment_selected
        ldx selected_option
        beq change_master
        cpx #8
        bcs ignore_option_change
        jsr increment_option
options_changed
        jsr draw_options
        jmp menu_wait
ignore_option_change
        jmp menu_wait
change_master
        lda trainer_master
        beq menu_master_yes
        jmp menu_master_no
activate_selected
        ldx selected_option
        cpx #8
        bcc increment_selected
        beq choose_game
        cpx #9
        beq choose_story
        bne choose_docs
choose_docs
        jsr show_docs
        jmp redraw_menu
choose_story
        lda #1
        bne leave_menu
choose_game
        lda #0
leave_menu
        sta chosen_action
        lda trainer_master
        bne leave_options_ready
        jsr clear_options
leave_options_ready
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

increment_option
        ldx selected_option
        lda trainer_master
        beq option_done
        dex
        cpx #6
        beq increment_world
        lda trainer_options,x
        eor #1
        sta trainer_options,x
        rts
increment_world
        inc trainer_options,x
        lda trainer_options,x
        cmp #7
        bcc option_done
        lda #0
        sta trainer_options,x
option_done
        rts
menu_master_yes
        lda #1
        sta trainer_master
        jmp wizard_begin_options
menu_master_no
        lda #0
        sta trainer_master
        jsr clear_options
        jmp options_changed

draw_options
        lda trainer_master
        beq draw_master_no
        +line 4,master_yes
        jmp master_drawn
draw_master_no
        +line 4,master_no
master_drawn
        lda #32
        ldx selected_option
        bne master_cursor_ready
        lda #62
master_cursor_ready
        sta FRONT_SCREEN+$0a0
        lda #0
        sta option_index
draw_option
        ldx option_index
        lda option_names_lo,x
        sta $fb
        lda option_names_hi,x
        sta $fc
        txa
        clc
        adc #7
        tax
        jsr print_line
        lda #32
        ldx option_index
        inx
        cpx selected_option
        bne no_cursor
        lda #62
no_cursor
        ldx option_index
        ldy #0
        sta ($fd),y
        ldy #27
        lda trainer_options,x
        cpx #6
        beq draw_world
        cmp #0
        beq draw_off
        lda #25
        sta ($fd),y
        iny
        lda #5
        sta ($fd),y
        iny
        lda #19
        bne finish_state
draw_off
        lda #14
        sta ($fd),y
        iny
        lda #15
        sta ($fd),y
        iny
        lda #32
        bne finish_state
draw_world
        clc
        adc #49
        sta ($fd),y
        iny
        lda #32
        sta ($fd),y
        iny
finish_state
        sta ($fd),y
        ldy #35
        lda option_keys_first,x
        sta ($fd),y
        iny
        lda option_keys_second,x
        sta ($fd),y
        inc option_index
        lda option_index
        cmp #7
        bne draw_option
        lda #32
        sta FRONT_SCREEN+$2f8
        sta FRONT_SCREEN+$320
        sta FRONT_SCREEN+$348
        ldx selected_option
        cpx #8
        bcc action_cursor_done
        lda #62
        cpx #8
        bne not_game_cursor
        sta FRONT_SCREEN+$2f8
        rts
not_game_cursor
        cpx #9
        bne docs_cursor
        sta FRONT_SCREEN+$320
        rts
docs_cursor
        sta FRONT_SCREEN+$348
action_cursor_done
        rts

show_docs
        lda #0
        sta doc_page
draw_doc_page
        jsr clear_screen
        +line 0,frame
        +line 1,docs_title
        +line 23,docs_navigation
        +line 24,page_hint
        lda doc_page
        clc
        adc #49
        sta FRONT_SCREEN+$3c6
        lda #doc_page_count+48
        sta FRONT_SCREEN+$3cb
        ldx doc_page
        lda doc_pages_lo,x
        sta $fb
        lda doc_pages_hi,x
        sta $fc
        lda #3
        sta doc_row
draw_doc_line
        ldx doc_row
        jsr print_line
        iny
        tya
        clc
        adc $fb
        sta $fb
        bcc doc_pointer_ready
        inc $fc
doc_pointer_ready
        inc doc_row
        lda doc_row
        cmp #22
        bne draw_doc_line
doc_wait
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
        cmp #5
        beq docs_done
        jmp doc_wait
previous_page
        dec doc_page
        bmi wrap_previous_page
        jmp draw_doc_page
wrap_previous_page
        lda #doc_page_count-1
        sta doc_page
        jmp draw_doc_page
next_page
        inc doc_page
        lda doc_page
        cmp #doc_page_count
        bcs wrap_next_page
        jmp draw_doc_page
wrap_next_page
        lda #0
        sta doc_page
        jmp draw_doc_page
docs_done
        rts

clear_screen
        ldx #0
clear_loop
        lda #32
        sta FRONT_SCREEN,x
        sta FRONT_SCREEN+$100,x
        sta FRONT_SCREEN+$200,x
        sta FRONT_SCREEN+$300,x
        lda #1
        sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $db00,x
        inx
        bne clear_loop
        rts

print_line
        lda rows_lo,x
        sta $fd
        lda rows_hi,x
        sta $fe
        ldy #0
print_character
        lda ($fb),y
        beq line_done
        cmp #97
        bcc not_lowercase
        cmp #123
        bcs not_lowercase
        and #$df
not_lowercase
        cmp #64
        bcc screen_code_ready
        and #63
screen_code_ready
        sta ($fd),y
        iny
        cpy #40
        bne print_character
line_done
        rts

; Returns one debounced event after release. Joystick and key codes are local
; to this frontend and are not a game-time keyboard hook.
wait_event
        jsr scan_input
        beq wait_event
        sta saved_event
wait_release
        jsr scan_input
        bne wait_release
        lda saved_event
        rts
scan_input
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
input_up
        lda #1
        rts
input_down
        lda #2
        rts
input_left
        lda #3
        rts
input_right
        lda #4
        rts
scan_keyboard
        lda #$ff
        sta $dc02
        lda #$f7
        sta $dc00
        lda $dc01
        and #2
        bne scan_no_answer
        lda #9
        rts
scan_no_answer
        lda #$ef
        sta $dc00
        lda $dc01
        and #$80
        bne scan_shift_keys
        lda #10
        rts
scan_shift_keys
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
shift_found
        inc shift_pressed
shift_ready
        lda #$fe
        sta $dc00
        lda $dc01
        and #$10
        beq input_start
        lda $dc01
        and #$20
        beq input_story
        lda $dc01
        and #2
        beq input_fire
        lda #$7f
        sta $dc00
        lda $dc01
        and #$10
        beq input_fire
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
        beq keyboard_cursor_right
        jmp input_left
keyboard_cursor_right
        jmp input_right
scan_cursor_down
        lda $dc01
        and #$80
        bne scan_digits
        lda shift_pressed
        bne shifted_cursor_up
        jmp input_down
shifted_cursor_up
        jmp input_up
input_start
        lda #6
        rts
input_story
        lda #7
        rts
input_docs
        lda #8
        rts
input_fire
        lda #5
        rts
scan_digits
        lda #$7f
        sta $dc00
        lda $dc01
        and #1
        beq digit_1
        lda $dc01
        and #8
        beq digit_2
        lda #$fd
        sta $dc00
        lda $dc01
        and #1
        beq digit_3
        lda $dc01
        and #8
        beq digit_4
        lda #$fb
        sta $dc00
        lda $dc01
        and #1
        beq digit_5
        lda $dc01
        and #8
        beq digit_6
        lda #$f7
        sta $dc00
        lda $dc01
        and #1
        beq digit_7
        lda #0
        rts
digit_1
        lda #16
        rts
digit_2
        lda #17
        rts
digit_3
        lda #18
        rts
digit_4
        lda #19
        rts
digit_5
        lda #20
        rts
digit_6
        lda #21
        rts
digit_7
        lda #22
        rts

rows_lo
!for row,0,24 { !byte <(FRONT_SCREEN+row*40) }
rows_hi
!for row,0,24 { !byte >(FRONT_SCREEN+row*40) }
option_names_lo !byte <option_lives,<option_time,<option_credits,<option_invulnerable,<option_long,<option_rapid,<option_world
option_names_hi !byte >option_lives,>option_time,>option_credits,>option_invulnerable,>option_long,>option_rapid,>option_world
option_keys_first !byte 6,6,6,6,3,19,32
option_keys_second !byte 49,51,53,55,61,32,32
frame !text "========================================",0
title !text "            FLIMBO'S QUEST",0
subtitle !text " TRAINER MENU - GAME KEYS SHOWN BELOW",0
columns !text "   OPTION                  ACTIVE  KEY",0
master_question !text " MAKE TRAINERS AVAILABLE?",0
active_question !text " ACTIVE AT THE START OF THE GAME?",0
question_keys !text " Y/N ANSWER OR LEFT/RIGHT AND FIRE",0
master_explanation !text " NO DISABLES ALL GAME TRAINER HOTKEYS",0
hotkeys_explanation !text " A NO HERE CAN BE TOGGLED ON IN GAME.",0
answer_yes !text "                YES",0
answer_no !text "                NO ",0
master_yes !text "  TRAINERS AVAILABLE?       YES",0
master_no !text "  TRAINERS AVAILABLE?       NO ",0
option_lives !text " 1 INFINITE LIVES",0
option_time !text " 2 INFINITE TIME",0
option_credits !text " 3 INFINITE CREDITS",0
option_invulnerable !text " 4 INVULNERABILITY",0
option_long !text " 5 LONG SHOTS",0
option_rapid !text " 6 RAPID FIRE",0
option_world !text " 7 START WORLD",0
skip_hint !text " LEFT-ARROW: SKIP WHEN TRAINERS=YES",0
navigate_hint !text " CURSOR UP/DOWN OR JOY 2: SELECT",0
change_hint !text " LEFT/RIGHT/FIRE OR 1-7: CHANGE",0
start_hint !text " F1  START GAME",0
story_hint !text " F3  ORIGINAL ANIMATED STORY",0
docs_hint !text " D   GAME GUIDE AND TRAINER KEYS",0
defaults_hint !text " NO DISABLES HOTKEYS AND LEVEL SKIP",0
docs_title !text "       FLIMBO'S QUEST GAME GUIDE",0
docs_navigation !text " LEFT/RIGHT: PAGE   FIRE OR D: MENU",0
page_hint !text " PAGE 1 OF 3",0
saved_mapping !byte 0
saved_bank !byte 0
saved_ddra !byte 0
saved_ddrb !byte 0
chosen_action !byte 0
selected_option !byte 0
option_index !byte 0
saved_event !byte 0
shift_pressed !byte 0
wizard_answer !byte 0
wizard_question_index !byte 0
doc_page !byte 0
doc_row !byte 0

!src "Source/game-docs.asm"
menu_end = *
!if * > $4000 { !error "Trainer frontend exceeds $2000-$3fff allocation" }
