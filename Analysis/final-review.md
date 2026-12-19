# Final source and scope review

2026-10-25. Read-only review of the candidate playable D64 with SHA-256
`fd2bc736bb502a04de391b35659bd24f59d2d6b3aaed6f6943c422d464bb2f63`.
This review adds no runtime qualification and changes no game/build inputs.

No additional blocking source defect was identified in the reviewed changes.

- The late adapter fits the original `$7660..$78ff` loader area; assembly
  rejects an overflow past `$7900`. Its `$0400` counterpart is used only before
  the main game takes that area for screen RAM. The 13 installed-state bytes
  are copied between the two pinned, independently relocated Bitfire builds.
- The five `AND #$fc` operand changes preserve the intended bank 0 or bank 3
  selection. Inspection of the following original instructions found no
  conditional branch depending on the altered upper-bit N/Z results before
  another flag-setting instruction. The `$79bc` replacement retains the
  original bank 3 and instruction byte count/cycle count.
- The `$26b7` substitution is guarded by original instruction bytes and has a
  separate native causal comparison in `hardware-state-check.md`. It uses the
  measured successful CIA value; it does not establish every physical disk
  protection or every possible later game path.
- The source reserve and loader-call pattern audit do not prove the absence of
  computed calls or self-modifying references. Native transition and ending
  checks are the relevant additional evidence. The helper's hard-coded
  installed-state addresses are valid for this pinned Bitfire revision and
  configuration; changing those requires a new symbol/state review.

Coverage limits to retain in the final report:

- Synthetic original-code goal progression is not a manual playthrough. It
  does not exhaust enemy collisions, death/restart, game-over, shop inventory,
  scoring/extra-life combinations, or every input timing.
- Story entry, exact loading and sampled animation do not establish a full
  narrative-duration presentation check.
- Emulated native 1541 tests do not certify physical drive/electrical behavior,
  every Ultimate firmware, passive devices outside 8..11, 1581, SD2IEC, or
  NTSC gameplay. The README states these limits.
- The preserved NBZ and lossless NIB are one capture. Independent C64 flux and
  complete physical protection preservation remain unverified.

Documentation observations: the build manifest's `native qualification
pending` status describes its build stage, so final acceptance must come from
the hash-bound final qualification report. The earlier Scope paragraph in
`hardware-state-check.md` says later transitions/wrap still require testing;
retain its historical context or link the completed transition report there
when available. No source change is requested by this review.
