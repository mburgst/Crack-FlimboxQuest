"""Create a small, standalone playtest package from the qualified regional disks."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'FlimbosQuest-Tester-PAL-NTSC-2026-10-26'
DISKS = {
    'FlimbosQuest-Ultimate-PAL.d64': 'ee43607699c057e3314f0e8a530106772668153aa84942bb51a3b2f7047cb493',
    'FlimbosQuest-Ultimate-NTSC.d64': 'dc7a8031205f59fae42e369e8c7d37a11d10afbbcba668864a461eda6af7c9bf',
}

README = '''FLIMBO'S QUEST - BUDDY TEST PACKAGE
26 October 2026

START HERE
Choose FlimbosQuest-Ultimate-PAL.d64 for a PAL C64, or
FlimbosQuest-Ultimate-NTSC.d64 for an NTSC C64.
The game, Bitfire loader, Dali-packed levels, trainer menu and in-game docs
are already on each disk. You do not need a separate packer or loader tool.

Use a compatible 1541 or drive emulator. In VICE, select the matching C64
video standard and a 1541 with true drive emulation enabled.
Mount the matching D64, then enter:
  LOAD"*",8,1
  RUN
Replace 8 with the actual loading device number if necessary.
Use joystick port 2. At the original title/attract screen, press fire to play.

TRAINER MENU
First answer TRAINERS AVAILABLE? YES/NO. The default is NO.
NO keeps normal rules and disables all six in-game trainer keys AND level skip.
YES asks SIX SEPARATE YES/NO questions about the initial trainer states.
An individual NO starts that effect off; its hotkey can enable it later when
master availability is YES. Use Y/N to answer, or joystick left/right and fire.
The review menu also offers starting world 1-7, game, story and game docs.
Changing master availability to NO clears the trainers and starting-world choice.

Frontend shortcuts: F1 game, F3 story, D docs.
Story exit: joystick2 DOWN or RUN/STOP, returning to fresh trainer questions.

IN-GAME KEYS (ONLY WHEN TRAINERS ARE AVAILABLE)
F1             Infinite lives
F3             Infinite time
F5             Free shop purchases
F7             Invulnerability
Commodore (C=) Longer shooting range
S              Rapid/automatic fire
C64 LEFT-ARROW Skip to the next world through the original transition

The six effect keys toggle independently. Release between presses; holding
a key should not toggle repeatedly. Enable free purchases BEFORE entering
the shop. Hold joystick fire to use automatic shooting.
LEFT-ARROW means the dedicated C64 key, not a cursor-left combination.
In an emulator, check the host-key mappings for C= and the C64 left-arrow.
RUN/STOP retains the original gameplay pause/resume function.

PLAYING
Joystick left/right moves; up jumps; down drops through a platform;
fire shoots; down with fire ducks. Find the flashing wanted creature,
collect its scroll and carry it to Dazz's shop. Complete the spell word
to progress. The in-game three-page guide has more instructions.

WHAT TO SEND BACK
Please use TEST-CHECKLIST.txt and FEEDBACK-TEMPLATE.txt. State your C64 region,
drive or emulator/firmware version and other connected IEC devices.
For a fault, give the exact steps and a photo or screenshot if possible.

TEST STATUS
These exact disk bytes passed PAL/NTSC VICE 3.10 checks for trainer controls,
IRQ loading, ending/wrap, story return and restart. Hardware feedback is welcome.
NTSC was tested on the 65-cycle/263-line model; old 64-cycle NTSC is unqualified.
The NTSC edition updates game/music logic on five of six display fields for
approximately PAL pace. Exact PAL timing and every SID sound detail are not
claimed. The existing full source/evidence release is retained separately.

SHA256SUMS.txt identifies every included payload. Utility credits and notices
are in CREDITS.txt and Notices/. This small ZIP is ready for playtesting.
'''

CHECKLIST = '''FLIMBO'S QUEST - TEST CHECKLIST
Mark each item PASS / FAIL / NOT TESTED. Test the disk matching your machine.
If both PAL and NTSC are available, record their results separately.

QUICK CHECK
[ ] Cold boot the disk; menu and original game start correctly.
[ ] Answer master availability NO. During gameplay, F1/F3/F5/F7/C=/S and
    dedicated LEFT-ARROW have no trainer/skip effect. Normal time/lives work.
[ ] Reboot, answer master YES. Six separate questions appear. Try mixed YES
    and NO answers; each effect starts in its chosen state.
[ ] All six hotkeys toggle their own option on and off. Holding a key does
    not repeatedly toggle it. Individual startup NO can be enabled by hotkey.

EFFECTS
[ ] Infinite lives: compare a death with the option off and on.
[ ] Infinite time: timer stops when enabled and resumes when disabled.
[ ] Free purchases: enable before entering a shop; purchases work without
    spending the genuine balance. Compare with the option off.
[ ] Invulnerability: enemy-contact damage is blocked when enabled.
[ ] C=: shooting range changes independently of rapid fire.
[ ] S: holding fire produces automatic shooting when enabled.

LOADING AND ENDING
[ ] With master YES, press/release LEFT-ARROW once per eligible world.
    Progress through all seven worlds, reach the ending, press fire and
    return to the first world. Trainers remain in their selected states.
[ ] Picture/music keep running during later level loads; no freezes or
    corrupted scenery after a load. Compare enabled and disabled trainers.
[ ] Start the original story; DOWN or RUN/STOP returns to fresh menu questions.
[ ] With master NO, ordinary deaths reach gameover; a new game restarts normally.
[ ] RUN/STOP pauses and resumes gameplay correctly.
[ ] On a fresh game start, use the ORIGINAL ATTRACT SCREEN F1 music toggle
    to mute music before pressing fire. Play and progress again: no freeze.
    This title-screen F1 action is separate from the in-game lives trainer.

IF THE HARDWARE IS AVAILABLE
[ ] Try another active loading device number (9, 10 or 11).
[ ] Try with other IEC drives connected; list all active/passive devices.
[ ] Try each selectable starting world (1-7).
[ ] Play through normal progression as well as the skip shortcut.

NOTES
A quick check need not be a full playthrough. Mark unavailable cases NOT TESTED.
If something fails, record machine/drive settings, starting options, world,
steps, expected result and actual result in FEEDBACK-TEMPLATE.txt.
'''

FEEDBACK = '''FLIMBO'S QUEST - TEST FEEDBACK

Date / tester:
Disk filename (PAL or NTSC):
C64 model and video standard:
Physical hardware / emulator:
Drive or drive-emulator model:
Firmware / emulator version:
Drive type / true-drive setting if emulated:
Active loading device number:
Other IEC devices connected (numbers and models):
Joystick / input setup:

Master trainers available YES/NO:
Initial options (lives, time, purchases, invulnerability, range, rapid fire):
Starting world:
Tests passed:
Tests failed:
Tests not performed:

ISSUE (copy this section for each separate issue)
World / screen / action:
Steps to reproduce:
Expected result:
Actual result:
Does it repeat after a cold start?
Does it also happen with master trainers NO?
Photo / screenshot / video filename:
Other notes:
'''

CREDITS = '''FLIMBO'S QUEST - CREDITS AND UTILITY NOTICES

Original game: System 3 / Euphoria and its credited authors.
Game resources derive from the preserved original; no other group's crack
or trainer implementation was used. This conversion adds its own regional
support, trainer menu, controls and story-return bridge.

Loader: Bitfire by Tobias Bindhammer / Bitbreaker and contributors.
Primary source: https://github.com/bboxy/bitfire
Pinned commit: 5a3964b533656332c12cc0904f2ce92f44499c6f
See Notices/Bitfire-LICENSE.txt for the complete supplied license.

Packer: Dali 0.3.5 by Tobias Bindhammer, using Salvador by Emmanuel Marty.
Official release: https://csdb.dk/release/?id=247483
Full runtime depacker/SFX notices accompany this binary distribution under
Notices/. The related ZX0 notice is also retained there.

The notices apply to their utility components. Original game copyrights
remain with their respective owners. Full source/research/test evidence
is retained in the separate larger release archive.
'''


def digest(data):
    return hashlib.sha256(data).hexdigest()


def notice(data):
    header, separator, _ = data.partition(b'!cpu')
    assert separator and b'Redistribution and use in source and binary forms' in header
    return header


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default=NAME, help='Fresh archive stem; existing ZIPs are preserved')
    args = parser.parse_args()
    assert args.name and Path(args.name).name == args.name and ':' not in args.name
    assert not args.name.lower().endswith('.zip')
    output = ROOT / 'Dist' / (args.name + '.zip')
    assert not output.exists(), 'Existing archive is preserved; choose a fresh --name'
    qualification_path = ROOT / 'Analysis/REGIONAL-QUALIFICATION.json'
    qualification_raw = qualification_path.read_bytes()
    qualification = json.loads(qualification_raw)
    assert qualification['status'] == 'qualified_with_limits'
    payload = {}
    frozen = {qualification_path: digest(qualification_raw)}

    def add(name, relative, transform=None):
        path = ROOT / relative
        raw = path.read_bytes()
        frozen[path] = digest(raw)
        payload[name] = transform(raw) if transform else raw

    for name, expected in DISKS.items():
        add(name, 'Dist/' + name)
        assert digest(payload[name]) == expected == qualification['artifact_sha256']['Dist/' + name]
        assert len(payload[name]) == 174848
    for name, content in [('README-FIRST.txt', README), ('TEST-CHECKLIST.txt', CHECKLIST),
                          ('FEEDBACK-TEMPLATE.txt', FEEDBACK), ('CREDITS.txt', CREDITS)]:
        payload[name] = content.replace('\n', '\r\n').encode('ascii')
    add('Notices/Bitfire-LICENSE.txt', 'tools/vendor/bitfire/source/LICENSE')
    add('Notices/Dali-depacker-NOTICE.txt', 'tools/vendor/dali035/dzx0_dali.asm', notice)
    add('Notices/Dali-SFX-NOTICE.txt', 'tools/vendor/dali035/sfx.asm', notice)
    add('Notices/ZX0-LICENSE.txt', 'tools/vendor/bitfire/source/packer/zx0/LICENSE')
    manifest = dict(title=args.name, date='2026-10-26', purpose='Standalone buddy playtest package',
                    regional_qualification_sha256=digest(qualification_raw),
                    files=[dict(path=name, bytes=len(data), sha256=digest(data))
                           for name, data in sorted(payload.items())])
    payload['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode('utf-8')
    sums = ''.join(digest(data) + '  ' + name + '\n' for name, data in sorted(payload.items()))
    payload['SHA256SUMS.txt'] = sums.encode('ascii')
    assert len(payload) == len({name.casefold() for name in payload})
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(payload.items()):
            info = zipfile.ZipInfo(args.name + '/' + name, date_time=(2026, 10, 26, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    assert output.stat().st_size < 1024 * 1024, 'Tester archive unexpectedly exceeds 1 MiB'
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert len(names) == len(set(names)) == len(payload)
        for name, expected in payload.items():
            actual = archive.read(args.name + '/' + name)
            assert actual == expected, name
    for path, expected in frozen.items():
        assert digest(path.read_bytes()) == expected, 'Input changed while packaging: ' + str(path)
    result = dict(status='pass', completed_utc=datetime.now(timezone.utc).isoformat(),
                  archive=output.relative_to(ROOT).as_posix(), bytes=output.stat().st_size,
                  sha256=digest(output.read_bytes()), members=len(payload),
                  qualified_disks_unchanged=True, crc_verified=True,
                  every_member_readback_verified=True, frozen_inputs_unchanged=True,
                  disk_sha256=DISKS)
    (ROOT / 'Analysis/tester-package-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    receipt = result['sha256'] + '  ' + output.name + '\n'
    (ROOT / 'Dist' / (args.name + '.sha256.txt')).write_text(receipt, encoding='ascii')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
