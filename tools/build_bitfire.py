"""Build the pinned upstream Bitfire loader/Dali streamer and d64write.

No game inputs are read; all output is under the selected build directory.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def number(value: str) -> int:
    return int(value.removeprefix('$').removeprefix('0x'), 16)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument('--resident', type=number)
    parser.add_argument('--install', type=number)
    parser.add_argument('--zp', type=number)
    parser.add_argument('--out', type=Path, default=root / 'Build' / 'Bitfire')
    parser.add_argument('--config', type=Path, default=root / 'Source' / 'bitfireconfig.inc')
    parser.add_argument('--acme', default=r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')
    parser.add_argument('--gcc', default=r'C:\msys64\mingw64\bin\gcc.exe')
    parser.add_argument('--skip-d64write', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = root / 'tools' / 'vendor' / 'bitfire' / 'source'
    work = out / 'work'
    shutil.copytree(source, work, dirs_exist_ok=True)
    config = args.config.resolve().read_text()
    for key, value in [('CONFIG_RESIDENT_ADDR', args.resident),
                       ('CONFIG_INSTALLER_ADDR', args.install), ('CONFIG_ZP_ADDR', args.zp)]:
        if value is None:
            continue
        if not 0 <= value <= (0xff if key == 'CONFIG_ZP_ADDR' else 0xffff):
            parser.error('address out of range')
        config, count = re.subn(r'(?m)^(' + key + r'\s*=\s*)[^;\n]+',
                                lambda m: m[1] + f'${value:04x}\t', config)
        assert count == 1, key
    (work / 'config.inc').write_text(config)
    (out / 'bitfireconfig.inc').write_text(config)
    log = []
    env = os.environ.copy()
    env['PATH'] = str(Path(args.gcc).parent) + os.pathsep + env.get('PATH', '')

    def run(command: list[str], cwd: Path) -> None:
        process = subprocess.run(command, cwd=cwd, capture_output=True, env=env)
        log.append('$ ' + subprocess.list2cmdline(command) + '\n' +
                   process.stdout.decode('utf-8', errors='replace') +
                   process.stderr.decode('utf-8', errors='replace'))
        (out / 'build.log').write_text('\n'.join(log), encoding='utf-8')
        if process.returncode:
            raise RuntimeError(f'Build failed; see {out / "build.log"}')

    loader = work / 'loader'
    # Local ACME 0.95.6 predates include-path options. Mirror the two parent
    # includes beside the assembly units; upstream source bytes remain intact.
    shutil.copyfile(work / 'config.inc', loader / 'config.inc')
    shutil.copyfile(work / 'music.inc', loader / 'music.inc')
    for name in ['resident', 'drivecode']:
        run([args.acme, '-f', 'plain', '-o', name,
             '--labeldump', name + '_labels.txt', name + '.asm'], loader)
    labels = {}
    for name in ['drivecode', 'resident']:
        text = (loader / (name + '_labels.txt')).read_text()
        for match in re.finditer(r'(?m)^\s*((?:bitfire_|link_|BITFIRE_)\w*)\s*=\s*\$([0-9a-fA-F]+)', text):
            labels[match[1]] = int(match[2], 16)
    include = ''.join(f'{name} = ${value:02x}\n' if value <= 0xff else
                      f'{name} = ${value:04x}\n' for name, value in sorted(labels.items()))
    (loader / 'loader_acme.inc').write_text(include)
    (out / 'loader_acme.inc').write_text(include)
    run([args.acme, '-f', 'cbm', '-o', 'installer',
         '--labeldump', 'installer_labels.txt', 'installer.asm'], loader)
    for name, dest in [('resident', 'resident.bin'), ('drivecode', 'drivecode.bin'),
                       ('installer', 'installer.prg')]:
        shutil.copyfile(loader / name, out / dest)
    (out / 'symbols.json').write_text(json.dumps(labels, indent=2) + '\n')
    if not args.skip_d64write:
        run([args.gcc, '-Ofast', '-Wall', '-static', '-o', str(out / 'd64write.exe'),
             'd64write.c', '-lm'], work / 'd64write')
    values = {m[1]: int(m[2], 16) for m in re.finditer(r'(?m)^(CONFIG_\w+)\s*=\s*\$([0-9a-fA-F]+)', config)}
    resident = (out / 'resident.bin').read_bytes()
    (out / 'resident.prg').write_bytes(values['CONFIG_RESIDENT_ADDR'].to_bytes(2, 'little') + resident)
    installer = (out / 'installer.prg').read_bytes()
    report = {'scope': 'Generic utility build; game/drive integration unqualified',
              'upstream_commit': '5a3964b533656332c12cc0904f2ce92f44499c6f',
              'resident_start': f'{values["CONFIG_RESIDENT_ADDR"]:04x}',
              'resident_end_exclusive': f'{values["CONFIG_RESIDENT_ADDR"] + len(resident):04x}',
              'resident_bytes': len(resident),
              'zp_start': f'{values["CONFIG_ZP_ADDR"]:02x}', 'zp_bytes': 11,
              'lax_constant_zp': f'{values["CONFIG_LAX_ADDR"]:02x}',
              'installer_start': f'{int.from_bytes(installer[:2], "little"):04x}',
              'installer_bytes': len(installer) - 2,
              'drivecode_bytes': (out / 'drivecode.bin').stat().st_size,
              'tool_sha256': {name: hashlib.sha256(Path(path).read_bytes()).hexdigest()
                              for name, path in [('acme', args.acme), ('gcc', args.gcc)]},
              'files': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in [out/'resident.bin',out/'resident.prg',out/'installer.prg',
                                  out/'drivecode.bin',out/'bitfireconfig.inc',out/'d64write.exe'] if p.exists()}}
    (out / 'footprint.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
