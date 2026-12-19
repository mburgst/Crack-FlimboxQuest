# Master availability, individual questions and revised keys

The frontend first asks whether trainers should be available, default NO.
YES leads through six separate startup-active YES/NO questions, then a review
menu. Each trainer is independent; a startup NO can subsequently be toggled by
its game key while master availability is YES. Global NO clears all six flags
and the selected starting world, and the runtime bypasses all key scanning and
level skipping. Game, story and documentation remain accessible in either mode.

Eight-byte ABI at frontend `$2003..$200a`, in order: lives, time, free purchases,
invulnerability, long range, automatic fire, zero-based starting world, master.
The boot/story bridge stages those at `$06f0..$06f7`; action is now `$06f8`.
The runtime options begin at `$022d` in this source generation; consumers use
the exported label instead of assuming that address.

Game keys are F1/F3/F5/F7, Commodore for longer shots, S for automatic fire,
and the dedicated C64 left-arrow key for the original level-transition path.
C= is PA7/PB5, S is PA1/PB5, and the function keys use PA0. A generic atomic
three-row scan leaves the original PA7 row selected before IRQs resume.

The scanner first samples PB with PA=$ff. Columns already grounded by a
joystick are ignored, preventing shared-column keys from producing an extra
trainer change when a direction/fire line grounds another row. An ambiguous
key is accepted after the conflicting joystick input is released.

The allocation remains `$01c0..$02a6`, retaining game scratch `$0250`, plus
130 bytes at `$7879..$78fa`; the original late-loader boundary `$7900` is intact.
`trainer-engine-cpu-proof.py` executes the emitted bytes through 896 master,
flag and world combinations, every revised key press/hold/release/toggle-back,
global-NO key/skip rejection, original completion routines and 30 modeled
joystick-grounding cases. It checks foreground X/Y/SP/C/D/I/V preservation.
Native PAL/NTSC CIA/loader/game qualification is separate from this flat-CPU
proof and is performed by the regional test drivers.
