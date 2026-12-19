!cpu 6510
* = $cd20
krill_game_load
        txa
!src "Source/krill-call.inc"
krill_late_end = *
!if * > $ce00 { !error "Late Krill wrapper overlaps original picture resource" }
