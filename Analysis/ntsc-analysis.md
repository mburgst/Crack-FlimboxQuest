# Original-derived NTSC adaptation

The regional implementation is independently derived from the decoded original
resources. It does not borrow patches from another release. The build keeps the
PAL and NTSC disk images separate; the preserved PAL image is not overwritten.
The source of executable patches is `tools/ntsc_patches.py`, with exact expected
bytes checked by the regional builder before each replacement.

## First failure: title synchronization

The original title's bottom interrupt starts at raster248, waits for raster256,
and then performs its SID/player and picture work. NTSC6567R8 has only263 lines.
That interrupt owns the short interval in which D011 bit7 is high, so foreground
waits at ACDD and ACF6 cannot observe their required condition. The unchanged
NTSC cold-boot diagnostic stopped before ACEF; changing these two original
`BIT D011 / BPL` waits to `LDA D012 / BMI` allowed the title, first load, attract
and gameplay to proceed. The five-byte replacements preserve instruction extent.

Native evidence: `ntsc-baseline-02/probe.json` records the unchanged failure;
`ntsc-title-sync-01/probe.json` records the successful causal successor. These
are diagnostic RAM changes to the preserved original-derived PAL release,
not qualification of a finished regional disk.

## Keep every raster interrupt

The game uses the upper interrupt at16AD to select the playfield VIC bank,
mode and sprites. The lower interrupt at1A89 selects the HUD presentation.
Skipping the whole interrupt chain would retain the HUD bank for a complete
field. The adaptation therefore runs the complete original rendering chain at
the native NTSC field rate, while holding game logic on one field in six.

Original movement and timer gates inspect zero-page32. The helper reserves bit7
temporarily; bit0 remains the genuine user pause state. The original pause key's
`EOR #1` preserves the temporary bit. A cached bit0 supplies the HUD's regional
`LDY #pause` operand, so held fields do not flash the pause indication.

The original phase counter at1C8A executes `INC 1E` on five fields and `BIT 1E`
on the sixth. The following original mask still keeps phase1E modulo4. This
distinguishes physical raster fields from logical gameplay updates. A separate
death-countdown helper omits the corresponding decrement on held fields.

The phase advances at frame entry, independently of the music enable flag.
This is necessary because original attract-screen F1 toggles bit7 of6B and can
leave music muted when gameplay starts. A clock advanced only by SID calls
would eventually freeze the game in its held phase. Normal music calls and
ending foreground waits use the independently advanced phase.

## Helper placement and installation

| Range | Size | Purpose |
|---|---:|---|
| 0300..033F |64 bytes | Frame, main music and ending wait gates |
| 0121..013E |30 bytes | Title/story music, death gate and two phase bytes |

The original game uses arrays from0340 upward, so the upper helper must never
cross0340. Original initialization data begins0140. The low helper ends013E,
and the original game's low stack operates below0121. Static saved-state checks
and a180-field native write watch found no gameplay writes in either helper
range. These are bounded observations, not a claim that arbitrary KERNAL calls
would be safe while the game is running.

The regional loader installs raw resources19 and20 after each original selector
load. This restores counters and the title music target. Story setup changes
only the target high byte at012E fromB0 toC0; the existing original story player
remains in use. The original trainer regions01C0..02A6 and7879..78FF are separate.
The independent clock does not depend on the timer routine, which an infinite
time trainer deliberately bypasses.

## Timing and sound domains

Primary [VICE timing definitions](https://raw.githubusercontent.com/VICE-Team/svn-mirror/main/vice/src/c64/c64.h)
define PAL as985248 CPU cycles/second,312 lines and63 cycles/line; NTSC6567R8
uses1022730,263 and65. Thus a PAL field is19656 cycles and an NTSC field17095.
Five logical updates per six NTSC fields approximate the original PAL pace;
this is not an exact wall-clock frequency identity. Raster rendering remains
native NTSC throughout. NTSCOLD has different line/cycle geometry and requires
its own native qualification before a compatibility claim.

The independently audited original SID note tables are scaled by
`round(word * 985248 / 1022730)`, with SHA256 guards for each complete split
low/high table. See `ntsc-sid-pitch.md` and `ntsc-sid-pitch.json` for the original
table boundaries,600-call traces per tune, and read/write audit. This corrects
nominal music-note pitch as well as the five-of-six player calls correcting
approximate tempo. Absolute portamento increments, filters, waveform behavior
and every modulation trajectory are not proven equivalent.

The separate sound-effect program at5104 mixes frequency bytes and control
commands. Its command streams remain unchanged; no unsafe blanket scaling is
applied. Its invocation cadence follows the same five-of-six logical phase.
The inactive Bitfire music hook at767E..7688 is replaced by a small SFX gate,
and the original dispatcher's JMP5104 is redirected there. The bit7 test omits
only the held tick; original music/SFX enable controls remain intact. This
changes sequencer/envelope timing, while leaving SFX tone commands and their
native NTSC pitch unchanged.

The eleven expected bytes at767E belong to our pinned PAL Bitfire conversion,
not pristine game code. With CONFIG_GAPS=1, that generic `link_music_play` hook
is called only by `link_player`, whose IRQ this conversion never installs:
the game keeps its original raster IRQ handlers. A180-field native execution
watch also saw zero calls to the unused hook. The regional build guards all
eleven converted bytes before reusing them; vendor source and binaries remain
unchanged. Full regional loader/ending tests cover the replacement's use.

## Evidence scope

`ntsc-support-transition-02/probe.json` passed title, first load, attract,
gameplay and the next real resource load using an earlier diagnostic helper.
That version still coupled phase to music; it is not the final implementation.
The present support source fixes the mute dependency and adds guarded nominal
pitch compensation. `ntsc-v2-flat-check.json` executes the emitted helper bytes
for user-pause0/1 crossed with music-enabled/muted states: all four cases retain
10 logical ticks per12 physical entries, preserve A/X/Y and stack depth, mask
the HUD correctly and exercise both death helper return paths. All seven main
tunes and the title/story players with retuned tables also complete600 calls
each with balanced stacks and unchanged tables. This flat6502 check has no VIC,
CIA or synthesized SID audio model; it is not native presentation evidence.

Full disk cold boots, trainers, hotkeys, all loading
transitions, ending/wrap, muted music, actual cadence and held-field screen
captures are qualified separately by the regional native suites. Their reports
must be consulted before calling the finished NTSC disk accepted.

## Native successor results recorded on26 October

The following reports execute the finished NTSC image with SHA256
`dc7a8031205f59fae42e369e8c7d37a11d10afbbcba668864a461eda6af7c9bf`.
They use the native NTSC model and60Hz power setting, true1541 drive emulation,
and monitor checkpoints. Keyboard fixtures change only VICE's input module.

| Report under Analysis/Native | Observed result |
|---|---|
| regional-ntsc-story-restart-01 | PASS: exact regional51200-byte story packet with intended runtime hooks,125 story IRQs, no resident writes; native story exit, four original death paths, gameover and new game with three lives; SP20 retained |
| regional-ntsc-story-device11-01 | PASS: active device11, passive8/9/10,123 story IRQs, actual RUN/STOP exit and frontend return retaining device11; all four images unchanged |
| regional-ntsc-cadence-01 | PASS:120 physical fields at17095.008 cycles/field,100 logical INC and20 held BIT fields; both rendering IRQs120, music100, SFX100; correct owned pause bit and HUD cache |
| regional-ntsc-stock-pause-02 | PASS: actual RUN/STOP pauses120 fields with zero movement/timer calls,100 music/SFX calls and all raster IRQs; actual release/repress resumes100 movement/timer ticks in120 fields; HUD uses bit0 throughout |

The death fixture executes the original damage instructions before letting the
real IRQ/death/restart paths run. It proves stack and restart behavior, not a
manual enemy-collision playthrough. The first stock-pause harness attempt01
omitted the explicit60Hz power CLI setting and was rejected by its configuration
preflight; corrected attempt02 is the accepted result.
