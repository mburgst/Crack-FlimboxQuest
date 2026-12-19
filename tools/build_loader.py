"""Build patched Krill r194 raw loader using the official ca65/ld65 recipe.

Runs the two upstream Perl generators directly, so GNU make is not required.
No game input is read. Resident, installer and zero-page locations are selectable.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def hexvalue(value: str) -> int:
    return int(value.removeprefix('$').removeprefix('0x'), 16)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument('--resident', type=hexvalue, default=0xc000)
    parser.add_argument('--install', type=hexvalue, default=0x1000)
    parser.add_argument('--zp', type=hexvalue, default=0xe0)
    parser.add_argument('--out', type=Path, default=root / 'Build' / 'Loader')
    parser.add_argument('--config', type=Path, default=root / 'Source' / 'loaderconfig.inc')
    parser.add_argument('--cc65-bin', type=Path, default=root / 'tools' / 'vendor' / 'cc65' / 'snapshot' / 'bin')
    parser.add_argument('--perl', default=r'C:\msys64\usr\bin\perl.exe')
    args = parser.parse_args()
    for value, maximum in [(args.resident, 0xffff), (args.install, 0xffff), (args.zp, 0xff)]:
        if not 0 <= value <= maximum:
            parser.error('address outside supported range')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    patched = root / 'tools' / 'vendor' / 'krill-r194' / 'source'
    work = out / 'work'
    shutil.copytree(patched, work, dirs_exist_ok=True)
    source = work / 'loader' / 'src'
    build = work / 'loader' / 'build'
    intermediate = build / 'intermediate'
    intermediate.mkdir(parents=True, exist_ok=True)
    config = out / 'loaderconfig.inc'
    shutil.copyfile(args.config.resolve(), config)
    log = []
    build_env = os.environ.copy()
    build_env.update({'_PLATFORM_': 'c64', 'PLATFORM': 'c64',
                      'INSTALL': f'{args.install:04x}',
                      'RESIDENT': f'{args.resident:04x}',
                      'ZP': f'{args.zp:02x}', 'PROJECT': 'flimbo-raw-compat'})

    def run(command: list[str], destination: Path | None = None) -> bytes:
        process = subprocess.run(command, cwd=source, capture_output=True, env=build_env)
        log.append('$ ' + subprocess.list2cmdline(command) + '\n' +
                   process.stdout.decode('utf-8', errors='replace') +
                   process.stderr.decode('utf-8', errors='replace'))
        (out / 'build.log').write_text('\n'.join(log), encoding='utf-8')
        if process.returncode:
            raise RuntimeError(f'build step failed: {command[0]} (see {out / "build.log"})')
        if destination:
            destination.write_bytes(process.stdout)
        return process.stdout

    ca65 = str(args.cc65_bin.resolve() / 'ca65.exe')
    ld65 = str(args.cc65_bin.resolve() / 'ld65.exe')
    common = [ca65, '--cpu', '6502X', '-g', '-t', 'c64', '-D', 'PLATFORM=64',
              '-I', '.', '-I', '../../shared', '-I', '../include',
              '-D', 'EXTCONFIGPATH', '-I', str(out)]
    resident_obj = intermediate / 'loader-nonreloc-c64.o'
    install_obj = intermediate / 'install-nonreloc-c64.o'
    run(common + ['-D', f'RESIADDR=0x{args.resident:x}', '-o', str(resident_obj), 'resident.s'])
    run(common + ['-D', f'INSTADDR=0x{args.install:x}', '-o', str(install_obj), 'install.s'])
    linkfile = intermediate / 'binary.link'
    run([args.perl, 'make-linkfile.pl', 'c64', f'{args.zp:x}',
         f'{args.install:x}', f'{args.resident:x}', '4000'], linkfile)
    mapfile = intermediate / 'loader-c64.map'
    run([ld65, '-C', str(linkfile), '-vm', '-m', str(mapfile),
         str(resident_obj), str(install_obj)])
    run([args.perl, 'make-loadersymbolsinc.pl', '194', 'flimbo-raw-compat',
         str(mapfile)], out / 'loadersymbols-c64.inc')
    for name in ['loader-c64.prg', 'install-c64.prg']:
        shutil.copyfile(build / name, out / name)
    shutil.copyfile(mapfile, out / 'loader-c64.map')
    artifacts = {}
    for name in ['loader-c64.prg', 'install-c64.prg']:
        data = (out / name).read_bytes()
        start = int.from_bytes(data[:2], 'little')
        artifacts[name] = {'load_address': f'{start:04x}',
                           'end_exclusive': f'{start + len(data) - 2:04x}',
                           'payload_bytes': len(data) - 2,
                           'sha256': hashlib.sha256(data).hexdigest()}
    report = {'scope': 'generic loader build; game integration not yet tested',
              'resident_address': f'{args.resident:04x}',
              'install_address': f'{args.install:04x}', 'zp_start': f'{args.zp:02x}',
              'config_sha256': hashlib.sha256(config.read_bytes()).hexdigest(),
              'ca65_sha256': hashlib.sha256(Path(ca65).read_bytes()).hexdigest(),
              'ld65_sha256': hashlib.sha256(Path(ld65).read_bytes()).hexdigest(),
              'artifacts': artifacts}
    (out / 'footprint.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
