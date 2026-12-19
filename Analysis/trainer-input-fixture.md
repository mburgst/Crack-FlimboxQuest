# Native keyboard/joyport fixture

The accepted runtime is `Native/ultimate-trainers-03/qualification.json`.
Its keyboard input fixture modifies only VICE's KEYBOARD1.1 snapshot module and
lets the C64 read the CIA matrix normally. It does not inject trainer state or
patch game RAM. Native hardware and host-keyboard mapping are separate claims.

Installed VICE3.10's JoyPort2Device37 is **I/O simulation**, not a standard
physical joystick model. Binary command `$a2` supplies raw active-low simulated
input pins, so `$ff` is neutral and `$ef` presses fire in the lower five bits.
However, its simulated read exposes the upper three PA bits as zero. Native
row0 `$fe` reads as `$1e`, and row7 `$7f` as `$1f`, leaving extra rows selected.
With that fixture, digit2 also appeared as F7. This was not trainer corruption.

The [primary I/O-simulation implementation](https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/joyport/joyport_io_sim.c)
currently masks writes to the lower five bits and ORs `$e0` on reads, protecting
the upper PA lines. The [primary device enumeration](https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/joyport/joyport.h)
identifies the I/O-simulation model separately from the normal joystick.

The final fixture selects no attached joystick device while exercising keyboard
input. It selects diagnostic model37 only for actual fire phases with all keys
released, then disables it again. For the ending, it disables model37 before
resuming the wrapped game. Normal keyboard scans then read PRA `$fe/$7f` and
independent column states. Focused native diagnosis02 verifies that F7 changes
only invulnerability and digit2 changes only rapid fire; its later load timeout
after repeatedly restoring an old drive snapshot is not used for acceptance.
The final continuous trained-build test completes all skip loads and ending.

No emulator, game-engine, or trainer source change was needed for this fixture
correction. The source engine remains SHA-256
`e6c96503e1e441b9d21fe4d290722f01432a8e661bc4d5b8ba06860ccf7beea2`.
