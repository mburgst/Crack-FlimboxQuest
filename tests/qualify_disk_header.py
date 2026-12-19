"""Load/list the real D64 directory in native BASIC and check its visible header."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
from hidden_vice import HiddenViceBinary
from regional import add_regional_arguments, verify_video, video_cli

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    add_regional_arguments(parser, build_folder=False)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    image = args.image.read_bytes()
    bam = image[17 * 21 * 256:17 * 21 * 256 + 256]
    assert bam[0x90:0xa0] == b'FLIMBO ULTIMATE'.ljust(16, b'\xa0')
    assert bam[0xa2:0xa4] == b'FU'
    media = (args.out / 'working-copy.d64').resolve()
    shutil.copyfile(args.image, media)
    report = dict(status='running', image_sha256=hashlib.sha256(image).hexdigest(),
                  disk_header_petscii=bam[0x90:0xa0].hex(),
                  scope='Cold BASIC LOAD directory/LIST; no game startup required')
    vice = HiddenViceBinary(VICE, args.out / 'vice.log', machine=args.video,
                            extra_cli=['-drive8type', '1541', '-drive8truedrive',
                                       '-8', str(media)] + video_cli(args.video))
    try:
        with vice:
            report['video_configuration'] = verify_video(vice, args.video)
            vice.resume_until(0xa474, timeout=60)
            vice.key_buffer(b'LOAD"$",8\r')
            vice.resume_until(0xffd5, timeout=45)
            vice.resume_until(0xe5cd, timeout=90)
            # List just line0: all23+ filenames otherwise scroll the header off.
            vice.key_buffer(b'LIST0-0\r')
            vice.run_instructions(60000)
            screen = vice.memory(0x0400, 0x07e7)
            (args.out / 'directory-screen.bin').write_bytes(screen)
            expected = bytes(ord(c) & 63 if 'A' <= c <= 'Z' else ord(c)
                             for c in 'FLIMBO ULTIMATE')
            # The DOS header intentionally uses reverse video; retain letter
            # identity while ignoring that display attribute.
            letters = bytes(code & 0x7f for code in screen)
            assert expected in letters, 'BASIC listing lacks normal letter screen codes'
            at = letters.index(expected)
            report['screen_header_offset'] = at
            report['screen_header_codes'] = screen[at:at + len(expected)].hex()
            report['normal_basic_charset_header_readable'] = True
            vice.screenshot(args.out / ('directory-' + args.video + '.png'))
            report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        raise
    finally:
        report['closure'] = vice.close()
        report['media_unchanged'] = media.read_bytes() == image
        assert report['media_unchanged']
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
