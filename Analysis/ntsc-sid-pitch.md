# Original SID pitch audit for NTSC

This is a read-only audit of the original decoded game PRGs. No outside music,
crack or trainer implementation was inspected, and this audit applies no patch.
Machine-readable original words, integer-scaled candidates, source hashes,
table guard hashes and original-player traces are in `ntsc-sid-pitch.json`.

## Clock and nominal pitch

The original Commodore [SID register description in the Programmer's Reference
Guide](https://csclub.uwaterloo.ca/~pbarfuss/C64_Programmers_Reference_Guide.pdf)
defines oscillator frequency as `word * clock / 16777216`. The current primary
[VICE C64 timing definitions](https://raw.githubusercontent.com/VICE-Team/svn-mirror/main/vice/src/c64/c64.h)
use PAL985248 Hz and NTSC1022730 Hz. Thus an unchanged word sounds1.0380432135
times higher on NTSC, a nominal increase of64.6398 cents. Skipping music calls
to correct tempo does not correct oscillator pitch.

To retain each original PAL nominal frequency, use
`(original_word * 985248 + 1022730//2) // 1022730`. This preserves the original
tuning rather than replacing it with a new concert-A table. Integer rounding
limits the nominal absolute frequency error to0.03048 Hz per entry.

## Proven table boundaries and use

| Resource/player | Low bytes | High bytes | Words |
|---|---|---|---:|
| Main13, music entry5506 | 5b57..5bb6 | 5bb7..5c16 | 96 |
| Title10, music entryb000 | b0f3..b151 | b152..b1b0 | 95 |
| Story12, music entryc000 | c0f3..c151 | c152..c1b0 | 95 |

The main player reads these at5690/5696,569e/56a4 and5952/595b or5966/596b,
then emits frequency bytes through597d..598b to SID registersd400/d401 plus
the voice offset. The same table also supplies differences for its vibrato
and slide calculations. Initialization59e4..5a40 modifies player state and
song pointers, but does not initialize or replace the frequency table.

The title reads its pairs atb3c5/b3cb andb4b8/b4bd, then emits register bytes
atb8ae/b8b6. Its initialization clears player state throughb0f2, immediately
before the frequency table. The next data beginningb1b1 is pattern-pointer
material and must not be included. The story player has corresponding reads
atc3c7/c3cd and the same pair of table bases, relocated by1000.

The title and story tables are byte-identical. Their indices1 and2 contain
nonchromatic valuesfcff andc400. They remain frequency-lookup slots, rather
than part of the following pointer table. Those two slots were not used in
the observed600 calls. Index0 was used by the title. The main table has a
zero-frequency index0 and a saturatedffff index95; index95 was actually read
by main tunes2 and3, so omitting it would leave a real unconverted lookup.

## Executed original-player observations

Flat6502 execution initialized the original main player for each of its seven
tunes0..6, then called the original5506 routine600 times. Each run completed
and wrote SID frequency registers. Separate600-call title and story runs also
completed. The JSON records every observed table index and write count. These
are emitted original instructions and data, with ordinary RAM and SID-register
storage; they are not a native audio capture or a proof of every future note.

The traces read main notes well into the high-frequency table, including95.
The title's observed indices were0 and49..69; the story's were within26..57.
These observations support the identified table use without inventing missing
music or depending on another release's SID data.

A second600-call trace per tune annotated each table access with its original
CPU address. All observed reads were the note/slide/vibrato lookup instructions:
main5690/5696/569e/56a4/57a1/57a5/57aa/57ad/5952/595b/5966/596b;
titleb3c5/b3cb/b4b8/b4bd/b5c3/b5c9/b600/b604/b609/b60c; and their relocated
story counterparts. No frequency-table byte was written in these runs. This
rules out a writable-state or pattern-command alias in the observed execution,
while retaining the finite-trace scope rather than claiming exhaustive proof.

## What table scaling does not establish

Both players add frequency-domain modulation after lookup. The main player
uses absolute increments at5535/5538 and5520/5523; the title also has explicit
register-domain slide increments and an optional+50hex offset atb8a5. Scaling
the note table corrects base notes and table-derived differences, but does not
prove matching pitch trajectories for all these absolute offsets, portamentos
or vibratos, including16-bit overflow behavior at extreme values. SID filter
response and analog-model differences are separate.

The game's sound-effect entry5104 is a different generator. It writes a high
frequency byte tod40f from52c5,Y at5172, clears the low byte tod40e at5177,
and later updates the high byte at5274 from command streams selected through
5119/5125. Those streams mix frequency data withfd/fe/ff control commands.
Blindly multiplying those bytes would corrupt commands. Leave that SFX program
unchanged unless it gets a dedicated parser and sound-effect qualification.

Consequently, table-only correction can honestly be called nominal music
pitch correction. It is not complete PAL-to-NTSC audio equivalence. Any applied
regional patches need their own guarded build records and native playback
qualification; this report is evidence for that work, not final acceptance.
