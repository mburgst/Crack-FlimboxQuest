"""Hidden-VICE check of the game guide: python TrainerMenu/test_guide.py pal|ntsc
Boots the disk, sets trainers, turns all eight pages with the stick, returns with D and
compares every page with game-docs.asm; the menu choices must survive."""
from pathlib import Path
import os, re, struct, sys
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
os.environ.setdefault('FLIMBO_MENU_BUILD', 'Build/Guide')
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT.parent / 'TrainerMenuKit/tests'))
import newmenu_input as menu  # noqa: E402
from hidden_vice import HiddenViceBinary  # noqa: E402
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def codes(line):
    return bytes(ord(c) & 63 if ord(c) >= 64 else ord(c) for c in line.upper().ljust(40))


def main(machine):
    tag = machine.upper()
    out = ROOT / 'Build/Guide/qual' / ('guide-' + machine); out.mkdir(parents=True, exist_ok=True)
    disk = ROOT / f'Build/Guide/{tag}/FlimbosQuest-Ultimate-Krill-{tag}-NewMenu-r4.d64'
    l = menu.frontend_labels(ROOT / ('Build/Guide/Krill-' + tag))
    text = re.findall(r'^Line\("(.*)"\)', (HERE / 'game-docs.asm').read_text(), re.M)
    ok = True

    def check(name, good, detail=''):
        nonlocal ok
        ok &= bool(good); print('PASS' if good else 'FAIL', f'[{machine}] {name}', detail, flush=True)
    with HiddenViceBinary(VICE, out / 'vice.log', machine=machine, warp=True, extra_cli=[
            '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(disk)]) as v:
        v.autostart(disk); v.resume_until(l['kit_tm_frame'], timeout=120)
        menu._device(v, 0); menu._frames(v, l, 20)
        for key in ('T', '2', '5', '7', '7'):
            menu._press(v, out, l, key)
        want = menu._values(v, l); v.screenshot(out / 'menu.png')
        menu.set_keys(v, out / 'kbd', ['D']); v.resume_until(l['kit_tm_exit'], timeout=30); menu.set_keys(v, out / 'kbd', [])
        for page in range(9):
            v.resume_until(l['doc_wait'], timeout=30)
            for _ in range(3): v.run_instructions(30000)
            screen = v.memory(0xcc00, 0xcfe7, 'ram')
            n = page % 8
            good = all(bytes(screen[(3 + i) * 40:(4 + i) * 40]) == codes(line) for i, line in enumerate(text[n * 19:n * 19 + 19]))
            check(f'page {n + 1} as in the source', good and bytes(screen[24 * 40:24 * 40 + 12]) == codes(f' PAGE {n + 1} OF 8')[:12])
            v.screenshot(out / f'page-{page + 1}.png')
            if page < 8:                # stick right: next page
                menu._device(v, 37); v.joystick(1, 255 ^ 8); v.run_instructions(60000); v.joystick(1, 255); menu._device(v, 0)
        def page_shown():
            v.resume_until(l['doc_wait'], timeout=30)
            for _ in range(3): v.run_instructions(30000)
            return bytes(v.memory(0xcc00 + 24 * 40, 0xcc00 + 24 * 40 + 11, 'ram'))
        for keys, n in ((['SPACE'], 2), (['LSHIFT', 'CRSR_RIGHT'], 1), (['CRSR_DOWN'], 2), (['LSHIFT', 'CRSR_DOWN'], 1)):
            menu.set_keys(v, out / 'kbd', keys); v.run_instructions(60000); menu.set_keys(v, out / 'kbd', [])
            check(f'{"+".join(keys)}: page {n}', page_shown() == codes(f' PAGE {n} OF 8')[:12])
        menu.set_keys(v, out / 'kbd', ['RETURN']); v.run_instructions(60000); menu.set_keys(v, out / 'kbd', [])
        menu._frames(v, l, 20)
        check('back in the menu, choices kept', menu._values(v, l) == want, want)
    print('RESULT', machine, 'PASS' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    sys.exit(not main(sys.argv[1]))
