FLIMBO'S QUEST - ORIGINAL-DERIVED BITFIRE / DALI CONVERSION
PAL AND NTSC EDITIONS - 2026-10-26

PLAY
Dist/FlimbosQuest-Ultimate-PAL.d64 is the updated PAL edition.
Dist/FlimbosQuest-Ultimate-NTSC.d64 is the NTSC adaptation.
Choose the disk for your C64. LOAD"*",device,1 then RUN. Joystick in port 2.
The disks use Bitfire with Dali compression and require a compatible 1541 or
true-drive emulator. They have no general KERNAL-loader fallback.

TRAINER QUESTIONS
First answer TRAINERS AVAILABLE? YES/NO (default NO).
NO starts with normal rules and disables every in-game trainer key, including
left-arrow skip. YES then asks SIX SEPARATE YES/NO questions:
  Infinite lives; infinite time; free purchases; invulnerability;
  longer shooting range; rapid/automatic fire.
Each answer independently sets that trainer's initial state. An individual
NO means initially off; its hotkey remains available when master availability
is YES. The review menu also offers starting world 1-7, game, original animated
story and a three-page game guide. Changing master availability to NO clears
all trainer choices and resets the starting world.

During normal gameplay, when trainers are available:
  F1 lives     F3 time     F5 free purchases     F7 invulnerability
  Commodore(C=) longer shooting range          S rapid/automatic fire
  Dedicated C64 LEFT-ARROW: original next-world transition
Each of the six effect keys toggles independently and is debounced. Release
between presses; toggle free purchases before entering the shop. Hold joystick
fire for automatic shooting. Left-arrow also reaches the ending after world 7.
The old 1/2 trainer aliases are removed. The left-arrow key is the C64 key at
the upper-left of its keyboard, not a cursor-left combination.

F1 starts the game from the frontend; F3 starts the original story. Joystick2
navigates and selects menu actions. Story exit is joystick2 DOWN or RUN/STOP;
it returns to fresh trainer questions. Docs/GAME-GUIDE.txt has the game rules.

PAL BACKUP AND OTHER DISKS
The previous trained PAL release is preserved byte-for-byte at:
Dist/Backup-PAL-2026-10-25/FlimbosQuest-Ultimate-PAL-25e95bb6.d64
SHA-256: 25e95bb663294d56dbc0b7c1ad273e11211c73ec4890b9c7ba00b2cfaff9aeab
Its complete prior source/evidence archive also remains locally available:
Dist/FlimbosQuest-Ultimate-Bitfire-Dali-2026-10-25.zip
The backup has the previous 1/2 keys and previous menu. Its source is in that
prior archive; current sources build the two new regional editions.
Dist/FlimbosQuest-Bitfire-Dali.d64 is the preserved untrained PAL conversion.
Dist/FlimbosQuest-Extracted-Dali.d64 is a standard-DOS DATA ARCHIVE with 17 named
files and 205 free blocks, not a runnable game. It contains 15 Dali resource
files plus unchanged ORIG-BOOT and ORIG-CORE. The runnable Bitfire disks use
numeric resources in an ordinary 35-track D64, rather than DOS level chains.

NTSC ADAPTATION
The original PAL title can deadlock on NTSC while waiting for a raster-high
interval occupied by its IRQ. The replacement uses a reachable low-raster
wait. New regional helpers retain every raster/multiplex IRQ, while advancing
game logic, timer, music, sound-effect sequencer and ending waits on five of
six fields. Music mute and original RUN/STOP pause remain independent.
Nominal music note tables are scaled for the NTSC CPU clock.

Measured native VICE cadence is 120/120 display IRQs on both regions; PAL has
120 game updates, NTSC 100. This is approximately 49.85 Hz on the tested NTSC
model versus 50.12 Hz PAL, not exact wall-clock identity. Some cosmetic text/
attract animation remains at native NTSC cadence. Sound-effect tone commands
retain their original values; exact SID timbre, modulation and SFX pitch
matching are not claimed. Analysis/ntsc-analysis.md explains the guards and
scope. Source/ntsc-support.asm and tools/ntsc_patches.py contain our adaptation.

SOURCE AND PROTECTION
All game code, graphics, sound, story and levels derive from the unchanged
preservation input in Original/. No other group's cracked game, patch, asset
or trainer implementation was used. CSDb descriptions/screenshots were used
only for feature research and regression ideas. Bitfire and Dali are separately
attributed general development utilities.

Original/provenance.json records URLs, metadata and hashes. The G64 and NBZ
match preservation64's verified UK PAL catalogue entry. The NIB is losslessly
unpacked from that same NBZ; it is not an independent dump. All 668 checksum-
valid sectors match the G64. No independent downloadable C64 flux capture was
found; complete physical/mastering protection preservation is unverified.
See research/original-preservation-audit.md and research/nib-audit.json.

The original identifies TIMEX-SYSTEM 3.0 by Ivo Herzeg. Its initializer uses
raster/CIA timing and interrupted-code addresses for decryption. We let the
preserved original pass natively in VICE, then used its captured loader and
depacker to reconstruct the resource streams. Those were checked against
original native RAM and canonical NIB payloads. The new startup loads decoded
resources through Bitfire, so the protected initializer is never executed.
This replaces that initialization boundary; it is not a claimed one-byte
physical disk-check patch. Analysis/protection-analysis.md records details.

Startup Bitfire resides at $0400; the later resident replaces the retired
original loader at $7660..$78ff because $0400 becomes visible screen RAM. Installed
hardware parameters transfer between residents. The adapter preserves the
original SP=$20 convention and supplies Bitfire's temporary CPU-DDR constant.
CIA2 SDR dependence is replaced by the successful original value $ff; VIC bank
writes retain video-bank selection while using legal IEC latch values.
Story return restores the overwritten adapter and original stack convention.
Build manifests record every guarded patch, resource hash and source input.

VERIFICATION
Analysis/REGIONAL-QUALIFICATION.json binds the new images to accepted tests.
Both regional editions cold-boot under actual PAL/NTSC VICE 3.10 settings with
true1541 emulation. Tests cover masterNO key rejection, six separate questions,
independent toggles/held keys/chords, all six effects, left-arrow through every
resource, active IRQ loading, ending/fire/wrap, story return, original death
paths, gameover and restart. NTSC also covers stock pause and muted music.
Every loaded packet is compared with its regional build reference. Native
screens and machine-cycle counts accompany the reports. Controlled original-
code damage/purchase/progression fixtures are documented; these checks are
not a manually played full game or physical-hardware certification.

Active-device 8 is covered on both current editions; NTSC also covers story
return from active 11 with passive 8/9/10. Earlier preserved PAL loader tests
cover active 8..11. Exact cases are in the reports. Physical drives, every
Ultimate firmware, SD2IEC and 1581 are not certified. The NTSC claim covers the
recorded 65-cycle/263-line model; old 64-cycle NTSC is not qualified here.

BUILD AND REPRODUCIBILITY
Run Build.cmd. Python 3.9+, py65, ACME, MSYS2 GCC and VICE c1541 are required;
native tests also use Pillow and VICE 3.10. Script tool paths are explicit.
The build audits NIB/G64, reconstructs streams with the original depacker,
compiles both Bitfire profiles, creates the baseline/archive and both regional
disks, and verifies each disk. Native qualification is separate.
Build/Regional-PAL/manifest.json and Build/Regional-NTSC/manifest.json record
the regional sources. Analysis/regional-reproducibility.json records an
isolated rebuild with no existing Build objects or Dist disks as build input;
all four complete delivery D64s must reproduce byte-for-byte.
The original depacker RAM capture and its prior hash-bound re-extraction proof
are retained as original-derived inputs; tests/probe_boot.py can reproduce it.

tools/finalize_regional.py requires the positive reports before sealing.
tools/package_regional.py verifies all archived members by size, SHA256 and
ZIP CRC. The ZIP contains sources, original inputs, utility licenses, docs,
current regional build products, PAL backup and selected positive evidence.
Historical reports keep their original image hashes and apply to those images.

RESEARCH AND CREDITS
research/trainer-catalogue.md documents CSDb trainer and bug research.
No Flimbo release or original-game bug-fix note by Nostalgia/Remember was
substantiated. Historical shop/death defects in other cracks are regression
ideas; no outside patch was imported. No unproven original bug is silently
patched. High-score saving is not implemented.

Loader: Bitfire by Tobias Bindhammer/Bitbreaker and contributors, pinned to
bboxy/bitfire commit 5a3964b533656332c12cc0904f2ce92f44499c6f.
Packer: Dali 0.3.5 by Tobias Bindhammer, using Salvador by Emmanuel Marty.
Original game: System 3/Euphoria and its credited authors.
Utility copyrights/licenses remain under tools/vendor/bitfire and dali035.
