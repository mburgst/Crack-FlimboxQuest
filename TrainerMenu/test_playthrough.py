"""All seven worlds in one run with the trainer keys, on the NewMenu-r4 disks.

python TrainerMenu/test_playthrough.py pal|ntsc [d64|d81]

Boots like run_wordkey.sh (qualify_ultimate_game.py with the new menu: trainers on,
all six options, world 1) and goes on in the same VICE, without snapshot restores, so
it also runs on a 1581. In every world: F1/F3/F5/F7, C= and SPACE switch their trainer
off and on again, RETURN completes the spell word, the left arrow leaves the world and
the next one must load. After world 7 the run follows the game to its end.
"""
from pathlib import Path
import json, os, sys, time
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT/'tests'))
sys.path.insert(0, str(HERE))
os.environ.setdefault('FLIMBO_MENU_BUILD', 'Build/Guide')
import newmenu_input  # noqa: E402
sys.modules['frontend_input'] = newmenu_input
import qualify_ultimate_game as Q  # noqa: E402
sys.path.insert(0, str(ROOT.parent/'TrainerMenuKit/tests'))
from keyboard_matrix import set_keys, KEYCODE  # noqa: E402
KEYCODE['LEFTARROW'] = 57
FIELD, HOOK, COUNT, WORLD, LENGTHS = 0x1c8a, 0x15c4, 0x2709, 0x998c, 0x73f9

machine = sys.argv[1]
kind = sys.argv[2] if len(sys.argv) > 2 else 'd64'
region = machine.upper()
out = ROOT/'Build/Guide/qual'/f'playthrough-{machine}-{kind}'
image = ROOT/f'Build/Guide/{region}/FlimbosQuest-Ultimate-Krill-{region}-NewMenu-r4.{kind}'
build = ROOT/f'Build/Guide/Krill-{region}'
import re
OPTIONS = int(re.search(r'trainer_options_runtime\s*=\s*\$([0-9a-fA-F]+)', (build/'trainer-engine-labels.txt').read_text())[1], 16)
checks = []
STATE = {}


def check(name, ok, detail=None):
    checks.append(dict(name=name, passed=bool(ok), detail=detail))
    print('PASS' if ok else 'FAIL', f'[{machine}-{kind}] {name}', '' if detail is None else detail, flush=True)


def playthrough(v):
    byte = lambda a: v.memory(a, a)[0]
    name = b'JoyPort2Device'        # no joystick: with device 37 the row 7 keys did not reach the game
    v.request(0x52, bytes([1, len(name)]) + name + b'\4' + bytes(4))

    def fields(n):
        for _ in range(n): v.resume_until(FIELD, timeout=30)
        v.resume_until(HOOK, timeout=30)

    def tap(key, n=4):
        set_keys(v, out/'kbd', [key]); fields(n)
        set_keys(v, out/'kbd', []); fields(n)
    keys = (('SPACE', 5), ('C=', 4), ('F1', 0), ('F3', 1), ('F5', 2), ('F7', 3))
    for world in range(7):
        check(f'world {world+1} running', byte(WORLD) == world, byte(WORLD)+1)
        fields(50)
        v.screenshot(out/f'world{world+1}.png')
        for key, i in keys:
            was = byte(OPTIONS+i); tap(key); off = byte(OPTIONS+i); tap(key)
            check(f'  {key} switches trainer {i+1} off and on', was == 1 and off == 0 and byte(OPTIONS+i) == 1, [was, off, byte(OPTIONS+i)])
        need = byte(LENGTHS+world); tap('RETURN')
        check('  RETURN completes the word', byte(COUNT) == need, [byte(COUNT), need])
        set_keys(v, out/'kbd', ['LEFTARROW']); v.resume_until(0x25de, timeout=30); set_keys(v, out/'kbd', [])
        if world == 6:
            break
        v.resume_until(0x7638, timeout=180)
        v.resume_until(FIELD, timeout=180); fields(30)
    # after world 7: follow the game for a while and record where it goes
    seen = []
    for i in range(12):
        for _ in range(40):
            v.run_instructions(50000)
        pc = v.registers()['PC']; seen.append(hex(pc))
        v.screenshot(out/f'end{i:02d}.png')
    # the closing story screen ("PRESS FIRE TO CONTINUE") waits in a loop at $9699-$96a0
    end = int(seen[-1], 16)
    check('after world 7 the closing story screen waits for fire (end00-end11)', 0x9699 <= end <= 0x96a0, dict(pcs=seen, world=byte(WORLD)))


class Vice(Q.HiddenViceBinary):
    def __enter__(self):
        r = super().__enter__()
        self.request(0xaa)          # window focus events right after the start clear VICE's key matrix
        time.sleep(2)
        self.registers()
        self.events.clear()
        return r

    def close(self):
        try:
            if not getattr(self, '_played', False) and STATE.get('ready'):
                self._played = True
                playthrough(self)
        except BaseException as e:
            check('playthrough ran to the end', False, repr(e))
            try: self.screenshot(out/'failure.png')
            except BaseException: pass
        return super().close()


Q.HiddenViceBinary = Vice
_orig_screenshot = Q.HiddenViceBinary.screenshot


def _screenshot(self, path, *a, **k):
    if Path(path).name == 'gameplay-2.png':
        STATE['ready'] = True
    return _orig_screenshot(self, path, *a, **k)


Vice.screenshot = _screenshot
if __name__ == '__main__':
    import shutil
    shutil.rmtree(out, ignore_errors=True)
    sys.argv = ['qualify_ultimate_game.py', '--folder', str(out), '--image', str(image), '--build-folder', str(build),
                '--video', machine, '--trainers', 'yes', '--options', '111111', '--start-world', '1'] \
        + (['--drive-type', '1581'] if kind == 'd81' else [])
    try:
        for attempt in range(3):    # a menu key is sometimes lost in a busy hidden VICE: boot again
            try:
                Q.main()
                break
            except AssertionError as e:
                if STATE.get('ready') or 'menu values' not in repr(e) or attempt == 2:
                    raise
                print('menu key lost, booting again:', e, flush=True)
                shutil.rmtree(out, ignore_errors=True)
    finally:
        ok = bool(checks) and all(c['passed'] for c in checks)
        (out/'playthrough.json').write_text(json.dumps(dict(passed=ok, checks=checks), indent=1))
        print('RESULT', machine, kind, 'PASS' if ok else 'FAIL', flush=True)
