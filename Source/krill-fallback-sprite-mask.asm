; Stock IEC timing cannot tolerate the game's combined sprite DMA/badlines.
; Redirect only IRQ stores, below the loaded resource, while fallback is busy.
; $cf15 is a temporary alias inside the music backup: the IRQ has already
; restored it to ZP, and its exit copies the updated music state back over it.
!cpu 6510
* = $7836
fallback_sprite_patch
        sta sprite_constant+1
        ldx #4
sprite_patch_loop
        lda sprite_patch_lo,x
        sta sprite_patch_store+1
        lda sprite_patch_hi,x
        sta sprite_patch_store+2
sprite_constant
        lda #0
sprite_patch_store
        sta $ffff
        dex
        bpl sprite_patch_loop
        rts
sprite_patch_lo !byte <$16f6,<$1ada,<$1b71,<$1dc0,<$21d8
sprite_patch_hi !byte >$16f6,>$1ada,>$1b71,>$1dc0,>$21d8
fallback_sprite_patch_end = *
!if * > $786f { !error "Fallback sprite protection exceeds allocation" }
