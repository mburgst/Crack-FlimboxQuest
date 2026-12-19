"""Make a compact, hash-checked tester ZIP only from qualified Krill disks."""
from pathlib import Path
import argparse,hashlib,json,zipfile
from datetime import datetime,timezone
from package_tester import CHECKLIST,FEEDBACK,notice

ROOT=Path(__file__).resolve().parents[1]
NAME='FlimbosQuest-Tester-Krill-PAL-NTSC-2026-10-28'
CHECKLIST=CHECKLIST.replace(
    '[ ] Picture/music keep running during later level loads; no freezes or\n    corrupted scenery after a load. Compare enabled and disabled trainers.',
    '[ ] Native Krill: picture/music keep running during later level loads;\n    no freezes or corrupted scenery after a load. Compare trainer states.\n[ ] Hold-SPACE compatibility mode: helper-load music pauses and hidden loading\n    sprites are expected. Check that sprites/music resume and levels are intact.')
FEEDBACK=FEEDBACK.replace('Active loading device number:',
    'Loading path (default native / hold-SPACE KERNAL):\nActive loading device number:')
README='''FLIMBO'S QUEST - KRILL / DALI BUDDY TEST PACKAGE
28 October 2026

Choose FlimbosQuest-Ultimate-Krill-PAL.d64 or the NTSC disk for your C64.
Everything required to play is on that disk, including the trainer and guide.
Mount it, then enter LOAD"*",8,1 and RUN. Use your actual IEC device number.
Use joystick port 2. FIRE at the original title/attract screen starts play.

LOADING
Loader by Krill. The game uses ordinary DOS files with Dali streaming packing.
The normal path installs native loading where supported. Hold SPACE when RUN
starts to select standard KERNAL loading, useful for other IEC devices.
KERNAL loading can be slower. Its helper load pauses animation/music; sprites
are hidden during compatibility loading to protect stock IEC transfer timing.
Original music IRQs run during the game-file transfer. Native loading retains
the original sprite display and IRQs.
For VICE use the matching C64 region and a drive with true drive emulation.
See QUALIFICATION.json for the exact tested images and emulated drive cases.
Physical SD2IEC, Ultimate and other modern device/firmware combinations still
need testing. Include exact firmware and all connected devices in feedback.

TRAINERS
First answer TRAINERS AVAILABLE? YES/NO. NO is the default and disables all
six effect hotkeys AND level skip. YES asks a separate YES/NO question for
each trainer. An individual NO starts that effect off; its hotkey can enable
it later while master availability remains YES.

F1: infinite lives       F3: infinite time       F5: free shop purchases
F7: invulnerability     Commodore (C=): longer shooting range
S: rapid/automatic fire (hold joystick FIRE to use it)
Dedicated C64 LEFT-ARROW: skip world using the original completion sequence.
Release a key between toggles. The cursor-left combination is not LEFT-ARROW.
The old 1/2 shooting keys are inactive. RUN/STOP retains gameplay pause/resume.

MENU, STORY AND GUIDE
F1 game, F3 original story, D game docs. Story exit: joystick DOWN or RUN/STOP.
The eight-page in-game guide covers controls, scrolls, shops, items and trainers.
LEFT/RIGHT or UP/DOWN turns pages; FIRE or D returns. GAME-GUIDE.txt contains
the expanded guide as a separate readable file. It is newly written factual
documentation, not a verbatim reproduction of the printed manual.

PLEASE CHECK
Use TEST-CHECKLIST.txt and FEEDBACK-TEMPLATE.txt. Also check these regressions:
- View the later story scenes, return, then start game: the first bottom title
  sprites should be hires, with no multicolor mode leaking from the story.
- LOAD"$",8 and LIST0-0: FLIMBO ULTIMATE should use normal letters.
- Visit all eight guide pages, including wrap in both directions.
- Test native/default and hold-SPACE loading on your actual drive/firmware.
- With more than one IEC device connected, record every device number/model.
- Skip through all seven worlds, reach the ending and FIRE to restart world1.

NTSC uses the standard 65-cycle/263-line model with game/music logic held on
one field in six. Old 64-cycle NTSC and exact physical SID timing are unqualified.
Hashes identify every included payload. Previous Bitfire releases are preserved
separately; this small package contains only the current Krill playtest build.
'''
CREDITS='''FLIMBO'S QUEST - CREDITS

Original game: System 3 / Euphoria and the game's credited authors.
All game code/assets derive from the preserved original capture. Other scene
releases were researched for behavior/documentation; their crack, trainer and
bug-fix code was not reused. This conversion's menu, trainers and adapters are
independently implemented. Original game copyrights remain with their owners.

Loader by Krill. Copyright 2022 Gunnar Ruthenberg.
Krill r194 with the author's two documented 2024 fixes:
https://csdb.dk/release/?id=226124
Runtime packing: matching historical Dali v0.3 bundled with Krill r194, by
Tobias Bindhammer, using Salvador by Emmanuel Marty and ZX0 by Einar Saukas.
The independent bootstrap uses a Dali 0.3.5 self-extracting program.
Utility copyright notices, conditions and disclaimers are retained in Notices/.
Source, preservation provenance and test evidence remain in the project folder.
'''

def sha(data):return hashlib.sha256(data).hexdigest()

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--qualification',type=Path,default=ROOT/'Analysis/KRILL-QUALIFICATION.json');p.add_argument('--name',default=NAME);a=p.parse_args()
 assert a.name==Path(a.name).name and ':' not in a.name
 qraw=a.qualification.read_bytes();q=json.loads(qraw)
 assert q['status']=='qualified_with_limits' and all(c['status']=='pass' for c in q['required_checks'])
 payload={};frozen={a.qualification.resolve():sha(qraw)}
 def add(name,path,transform=None):
  path=path.resolve();b=path.read_bytes();frozen[path]=sha(b);payload[name]=transform(b) if transform else b
 for region in ('PAL','NTSC'):
  name='FlimbosQuest-Ultimate-Krill-'+region+'.d64';add(name,ROOT/'Dist'/name)
  assert len(payload[name])==174848 and sha(payload[name])==q['artifact_sha256']['Dist/'+name]
 for name,body in [('README-FIRST.txt',README),('CREDITS.txt',CREDITS),('TEST-CHECKLIST.txt',CHECKLIST),('FEEDBACK-TEMPLATE.txt',FEEDBACK)]:
  payload[name]=body.replace('\n','\r\n').encode('ascii')
 add('GAME-GUIDE.txt',ROOT/'Docs/GAME-GUIDE.txt');payload['QUALIFICATION.json']=qraw
 add('Notices/Krill-README-and-LICENSE.txt',ROOT/'tools/vendor/krill-r194/source/loader/README')
 add('Notices/Dali-streaming-depacker-NOTICE.txt',ROOT/'tools/vendor/krill-r194/source/loader/src/decompress/zx0decomp.s',lambda b:b.split(b'.FEATURE',1)[0])
 add('Notices/Dali-bootstrap-SFX-NOTICE.txt',ROOT/'tools/vendor/dali035/sfx.asm',notice)
 add('Notices/ZX0-LICENSE.txt',ROOT/'tools/vendor/bitfire/source/packer/zx0/LICENSE')
 payload['MANIFEST.json']=(json.dumps(dict(name=a.name,date='2026-10-28',files=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in sorted(payload.items())]),indent=2)+'\n').encode()
 payload['SHA256SUMS.txt']=''.join(sha(b)+'  '+n+'\n' for n,b in sorted(payload.items())).encode('ascii')
 out=ROOT/'Dist'/(a.name+'.zip');assert not out.exists()
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(payload.items()):
   info=zipfile.ZipInfo(a.name+'/'+n,date_time=(2026,10,28,0,0,0));info.external_attr=0o100644<<16
   z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 assert out.stat().st_size<1024*1024
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and len(z.namelist())==len(payload)
  assert all(z.read(a.name+'/'+n)==b for n,b in payload.items())
 assert all(sha(p.read_bytes())==expected for p,expected in frozen.items())
 result=dict(status='pass',archive=out.relative_to(ROOT).as_posix(),bytes=out.stat().st_size,sha256=sha(out.read_bytes()),members=len(payload),crc_and_readback_verified=True,frozen_inputs_unchanged=True,completed_utc=datetime.now(timezone.utc).isoformat())
 (ROOT/'Analysis/krill-tester-package-audit.json').write_text(json.dumps(result,indent=2)+'\n');out.with_suffix('.sha256.txt').write_text(result['sha256']+'  '+out.name+'\n')
 print(json.dumps(result,indent=2))

if __name__=='__main__':main()
