# Protection, trainer and bug-fix scope

The original identifies TIMEX-SYSTEM3.0 by Ivo Herzeg. The unchanged original
completed that timing-dependent initializer in VICE. Its captured loader and
depacker recovered the disk's resources, which were checked against native RAM
and the canonical NIB's valid sectors. The new startup loads those resources
through Bitfire. This replaces the protected initialization path; it does not
claim a located one-byte patch to every physical disk check. See
`Analysis/protection-analysis.md` and `research/original-preservation-audit.md`.

The six independently written trainers match the documented effects researched
in `research/trainer-catalogue.md`. No outside crack or trainer implementation
was reused. The runtime occupies the retired selector and unused low RAM, plus
the late loader's spare tail. Original-code/native write watches, emitted-code
checks and native integration reports document that allocation.

No substantiated original-game fix note was found in the inspected Nostalgia,
Remember or other Flimbo release metadata. The reported shop-credit and
intro/death crashes belong to later adaptations. Our regression checks cover
free purchases and the original death stack convention. The new story-return
path also fixes integration problems exposed by its native test: story bank
writes must preserve Bitfire's IEC pins, the story's KERNAL IOINIT must be
replaced by the keyboard setup it needs, and the overwritten loader adapter
must be reloaded before another resource request. The original SP=$20 is
restored before entering the selector/game path.

Previous PAL-backup-only source-comment erratum: the comment beside
`trainer_start_valid` in `Source/trainer-engine.asm` describes the pristine main
program's `$998c` sentinel as1. The verified value is `$0a`; each loaded world
resource supplies its actual0-6 index. The emitted code and native seven-world
tests use the correct values. The branch override also ensures a selected
nonzero world reloads after a previous world0 session. This comment has no
effect on that backup's binary; the current source has the corrected comment.

PAL VICE/1541 results and controlled progression/damage fixtures are not a
manual playthrough or physical hardware certification. Independent C64 flux
and complete physical protection preservation remain unverified. Every source
capture remains unchanged.
