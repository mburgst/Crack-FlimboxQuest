"""Build the unchanged Dali v0.3 bundled with the pinned Krill r194 source."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Build/KrillTools'
SOURCE = ROOT / 'tools/vendor/krill-r194/source/loader/tools/dali'
GCC = Path(r'C:\msys64\mingw64\bin\gcc.exe')
ACME = Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')


def main():
    OUT.mkdir(exist_ok=True)
    work = OUT / 'dali'
    shutil.copytree(SOURCE, work, dirs_exist_ok=True)
    inputs = {p.relative_to(SOURCE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in SOURCE.rglob('*') if p.is_file()}
    log = []
    env = os.environ.copy()
    env['PATH'] = str(GCC.parent) + os.pathsep + env.get('PATH', '')

    def run(args):
        process = subprocess.run([str(a) for a in args], cwd=work, capture_output=True, env=env)
        log.append(subprocess.list2cmdline([str(a) for a in args]) + '\n' +
                   process.stdout.decode(errors='replace') + process.stderr.decode(errors='replace'))
        (OUT / 'build.log').write_text('\n'.join(log))
        assert process.returncode == 0, 'See Build/KrillTools/build.log'

    for suffix, fast, array in [('small', False, 'decruncher_small'), ('fast', True, 'decruncher')]:
        binary, labels = work / ('sfx_' + suffix + '.prg'), work / ('sfx_' + suffix + '.labels')
        run([ACME, '-f', 'cbm'] + (['-DSFX_FAST=1'] if fast else []) + ['-o', binary,
             '--labeldump', labels, work / 'sfx.asm'])
        symbols = re.findall(r'^\s*(DALI_\w+)\s*=\s*\$([0-9a-f]+)', labels.read_text(), re.M | re.I)
        header = ''.join('#define %s 0x%s\n' % row for row in symbols)
        header += 'static const char ' + array + '[] = {' + ','.join(str(v) for v in binary.read_bytes()) + '};\n'
        (work / ('sfx_' + suffix + '.h')).write_text(header)
    salvador = work / 'salvador/src'
    objects = []
    sources = [salvador / name for name in ('salvador.c', 'expand.c', 'matchfinder.c', 'shrink.c')]
    sources += [salvador / 'libdivsufsort/lib' / name for name in
                ('divsufsort.c', 'divsufsort_utils.c', 'sssort.c', 'trsort.c')]
    for source in sources:
        obj = OUT / (source.stem + '.o')
        extra = ['-Dmain=salvador_main'] if source.name == 'salvador.c' else []
        run([GCC, '-std=gnu17', '-O2', '-I', salvador, '-I', salvador / 'libdivsufsort/include'] + extra +
            ['-c', source, '-o', obj])
        objects.append(obj)
    executable = OUT / 'dali-krill-r194.exe'
    run([GCC, '-std=gnu17', '-O2', '-static', '-s', work / 'dali.c'] + objects + ['-o', executable])
    for relative, expected in inputs.items():
        assert hashlib.sha256((SOURCE / relative).read_bytes()).hexdigest() == expected
    result = dict(status='built; decompression qualification separate',
                  version='Dali v0.3, exact Krill r194 bundle format',
                  source_root=SOURCE.relative_to(ROOT).as_posix(), source_sha256=inputs,
                  executable=executable.relative_to(ROOT).as_posix(),
                  executable_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
                  vendor_source_unchanged=True)
    (OUT / 'provenance.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'version', 'executable', 'executable_sha256')}, indent=2))


if __name__ == '__main__':
    main()
