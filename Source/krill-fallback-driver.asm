; Stock KERNAL loads the temporary Krill fallback core into graphics scratch.
; Its LOADCOMPD then reads/decompresses the requested ordinary DOS file.
!cpu 6510
!src "Build/KrillGame/fallback-ram-irq-labels.inc"
* = $7660
fallback_sprite_patch = $7836
fallback_load
        stx resource+1
        php
        sei
        tsx
        stx old_sp
        lda $0101,x
        and #4
        sta old_i
        lda $d01a
        sta old_irq_mask
        and #$fe
        sta $d01a                ; Stock LOAD of the small helper needs stable IEC timing.
keep_irq_mask
        lda $d015
        sta old_sprites
        lda #0
        sta $d015
        ldx #0
save_stack
        lda $0140,x
        sta $ce00,x
        inx
        cpx #$c0
        bne save_stack
        ldx #$7f
save_zp
        lda $80,x
        sta $cec0,x
        dex
        bpl save_zp
        ldx #$1d
save_file_tables
        lda $0259,x
        sta $cfc0,x
        dex
        bpl save_file_tables
        lda #$cf
        jsr fallback_sprite_patch
        sei
        ldx #$ff
        txs
        lda $fffe
        sta fallback_real_vector
        lda $ffff
        sta fallback_real_vector+1
        lda #<fallback_ram_irq
        sta $fffe
        lda #>fallback_ram_irq
        sta $ffff
        lda #0
        ldx #$2f
initialize_kernal_work
        sta $90,x                ; In particular, clear deferred IEC byte flag $94.
        dex
        bpl initialize_kernal_work
        lda #3
        sta $9a
        lda #$ff
        sta $91
        lda fallback_device
        sta $ba
        lda #$37
        sta $01
        lda #2
        ldx #<core_name
        ldy #>core_name
        jsr $ffbd
        lda #1
        ldx fallback_device
        ldy #1
        jsr $ffba
        lda #0
        jsr $ffd5
        bcs failed
        lda #$35
        sta $01
        lda old_i
        bne call_masked
        lda old_irq_mask
        sta $d01a
        cli
call_masked
resource
        lda #0
        clc
        adc #65
        sta filename+1
        ldx #<filename
        ldy #>filename
        jsr $ca14
        bcs failed
        sei
        lda #$d0
        jsr fallback_sprite_patch
        ldx #$1d
restore_file_tables
        lda $cfc0,x
        sta $0259,x
        dex
        bpl restore_file_tables
        ldx old_sp
        txs
restore_masked
        ldx #0
restore_stack
        lda $ce00,x
        sta $0140,x
        inx
        cpx #$c0
        bne restore_stack
        ldx #$7f
restore_zp
        lda $cec0,x
        sta $80,x
        dex
        bpl restore_zp
        lda fallback_real_vector
        sta $fffe
        lda fallback_real_vector+1
        sta $ffff
        lda old_irq_mask
        sta $d01a
        lda old_sprites
        sta $d015
        plp
        rts
failed
        sei
        sta error_code
error_loop
        inc $d020
        jmp error_loop
old_sp !byte 0
old_i !byte 0
old_irq_mask !byte 0
old_sprites !byte 0
error_code !byte 0
filename !byte 70,65,0
core_name !byte 70,89 ; FY
fallback_body_end = *
!if * > $777f { !error "Fallback body overlaps IRQ bridge" }
!fill $777f-*,0
fallback_device !byte 8
!bin "Build/KrillGame/fallback-irq.prg",,2
!if * != $77ca { !error "Unexpected KERNAL IRQ bridge size" }
!bin "Build/KrillGame/fallback-ram-irq.prg",,2
!if * != $7836 { !error "Unexpected RAM IRQ isolation size" }
!bin "Build/KrillGame/fallback-sprite-mask.prg",,2
!if * > $786f { !error "Fallback IRQ exceeds allocation" }
!fill $786f-*,0
fallback_sfx_gate
        bit $32
        bmi fallback_sfx_held
        jmp $5104
fallback_sfx_held
        rts
!fill $7879-*,0
fallback_driver_end = *
