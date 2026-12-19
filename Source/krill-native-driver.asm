; Native decoder occupies only the original retired loader allocation.
; The temporary context wrapper is fetched before each resource because the
; original graphics expander uses its $ca00 workspace after loading.
!cpu 6510
* = $7660
        jmp native_request
!bin "Build/KrillNativeGame/loader-c64.prg",,2
!if * != $785d { !error "Unexpected native Krill footprint" }
native_request
        stx native_resource+1
        ldx #<native_wrapper_name
        ldy #>native_wrapper_name
        jsr $7663
native_resource
        ldx #0
        jmp $ca00
native_wrapper_name !byte 70,88,0 ; FX
native_driver_body_end = *
!if * > $786f { !error "Native adapter exceeds allocation" }
!fill $786f-*,0
native_sfx_gate
        bit $32
        bmi native_sfx_held
        jmp $5104
native_sfx_held
        rts
!fill $7879-*,0
native_driver_end = *
