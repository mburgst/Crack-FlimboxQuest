"""Native check of the RETURN key (W up to r3) (complete the spell word) in the NewMenu-r4 disks.

python TrainerMenu/test_wordkey.py pal|ntsc
Starts from the gameplay snapshots that run_wordkey.sh leaves behind (real boot and menu).
Keys are CIA matrix keys. Reaching Dazz's door is replaced by a call of the game's own door
routine $25de; everything after it (shop, word test, loading the next world) runs natively.
"""
from pathlib import Path
import json, shutil, sys, time
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT.parent / 'TrainerMenuKit/tests'))
from hidden_vice import HiddenViceBinary  # noqa: E402
from keyboard_matrix import set_keys, KEYCODE  # noqa: E402
KEYCODE['LEFTARROW'] = 57
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
QUAL = ROOT / 'Build/Guide/qual'
FIELD, HOOK, COUNT, WORLD, LENGTHS, PANEL = 0x1c8a, 0x15c4, 0x2709, 0x998c, 0x73f9, 0x2d54
import re as _re
OPTIONS = int(_re.search(r'trainer_options_runtime\s*=\s*\$([0-9a-fA-F]+)', (ROOT / 'Build/Krill-PAL/trainer-engine-labels.txt').read_text())[1], 16)


def run(machine, case, trainers):
    source = QUAL / f'{machine}-{case}' / 'gameplay-2.vsf'
    out = QUAL / f'word-{machine}-{case}'; out.mkdir(parents=True, exist_ok=True)
    checks = []
    media = (out / 'working-copy.d64').resolve(); shutil.copyfile(source.with_name('working-copy.d64'), media)

    def check(name, ok, detail=None):
        checks.append(dict(name=name, passed=bool(ok), detail=detail))
        print('PASS' if ok else 'FAIL', f'[{machine}-{case}] {name}', '' if detail is None else detail, flush=True)
    with HiddenViceBinary(VICE, out / 'vice.log', machine=machine, warp=True,
                          extra_cli=['-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(media)]) as v:
        v.request(0xaa); time.sleep(1.5); v.registers(); v.events.clear()
        v.restore(source)
        byte = lambda a: v.memory(a, a)[0]
        name = b'JoyPort2Device'; v.request(0x52, bytes([1, len(name)]) + name + b'\4' + bytes(4))

        def fields(n):
            for _ in range(n): v.resume_until(FIELD, timeout=30)
            v.resume_until(HOOK, timeout=30)

        def tap(key):
            set_keys(v, out / 'kbd', [key]); fields(4); held = byte(COUNT)
            set_keys(v, out / 'kbd', []); fields(4)
            return held
        world = byte(WORLD); need = byte(LENGTHS + world)
        exits = v.checkpoint(0x25de, stop=False)
        check('word starts empty', byte(COUNT) == 0, dict(world=world + 1, length=need))
        v.screenshot(out / '1-before.png')
        for other in ('S', 'W'): tap(other)
        check('another key leaves the word alone', byte(COUNT) == 0)
        rapid = OPTIONS + 5; was = byte(rapid); tap('SPACE')
        check('SPACE toggles rapid fire' if trainers else 'trainers off: SPACE does nothing', byte(rapid) == (was ^ 1 if trainers else was), [was, byte(rapid)])
        tap('SPACE'); check('SPACE again restores it', byte(rapid) == was)
        tap('RETURN')
        panel = list(v.memory(PANEL, PANEL + 5))
        if not trainers:
            check('trainers off: RETURN does nothing', byte(COUNT) == 0 and not any(panel))
        else:
            check('RETURN fills the word and the panel', byte(COUNT) == need and all(panel[:need]) and not any(panel[need:]), dict(count=byte(COUNT), panel=panel))
            fields(150); v.screenshot(out / '2-after-w.png')
            check('the world goes on: no exit, no death', v.checkpoint_info(exits)['hits'] == 0 and byte(WORLD) == world and not byte(0x31) and not byte(0x13))
            tap('RETURN'); check('RETURN again changes nothing', byte(COUNT) == need)
            v.snapshot(out / 'word-done.vsf')
            def door():
                regs = v.registers(); v.call(0x25de, timeout=15)
                v.set_registers(**{k: regs[k] for k in ('PC', 'A', 'X', 'Y', 'SP', 'FL')})
                return v.resume_until_any([0x1fe3, 0x1ff8], timeout=60)   # word complete / shop stays open
            check('at the door the word is accepted', door() == 0x1fe3)
            v.resume_until(0x20fe, timeout=30); v.resume_until(0x7638, timeout=120)
            v.resume_until(FIELD, timeout=120); fields(60)
            check('the next world is loaded with an empty word', byte(WORLD) == world + 1 and byte(COUNT) == 0, byte(WORLD) + 1)
            tap('RETURN'); check('RETURN works there too', byte(COUNT) == byte(LENGTHS + world + 1), byte(COUNT))
            v.screenshot(out / '3-next-world.png')
            v.restore(source); v.request(0x52, bytes([1, len(name)]) + name + b'\4' + bytes(4)); fields(3)
            check('without RETURN the shop stays open', door() == 0x1ff8)
            v.restore(out / 'word-done.vsf'); set_keys(v, out / 'kbd', ['LEFTARROW'])
            v.resume_until(0x25de, timeout=30); set_keys(v, out / 'kbd', [])
            check('left arrow still leaves the world', True)
    ok = all(c['passed'] for c in checks)
    (out / 'result.json').write_text(json.dumps(dict(passed=ok, checks=checks), indent=1))
    print('RESULT', machine, case, 'PASS' if ok else 'FAIL', flush=True)
    return ok


if __name__ == '__main__':
    m = sys.argv[1]
    sys.exit(not all([run(m, 'yes', True), run(m, 'no', False)]))
