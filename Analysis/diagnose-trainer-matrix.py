import sys,json,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tests'))
from qualify_transitions import BufferedVice
from keyboard_snapshot import set_keys
out=root/'Analysis/Native/trainer-matrix-diag-02';out.mkdir(exist_ok=False)
manifest=json.loads((root/'Build/Ultimate/manifest.json').read_text());labels=manifest['trainer_symbols'];scan=labels['trainer_scan_keys'];options=labels['trainer_options_runtime']
v=BufferedVice(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),out/'vice.log');v.timeout_scale=3
result={'cases':[]}
try:
    with v:
        result['banks']=v.banks
        for i,names in enumerate(((),('F7',),('2',),('LEFT_ARROW',))):
            v.restore(root/'Analysis/Native/ultimate-trainers-02/effects-complete.vsf')
            name=b'JoyPort2Device';v.request(0x52,bytes([1,len(name)])+name+b'\4'+struct.pack('<I',0))
            set_keys(v,out,'case%d'%i,names)
            before=list(v.memory(options,options+6))
            v.resume_until(scan+7,timeout=30)
            row0=dict(registers=v.registers(),io=list(v.memory(0xdc00,0xdc03,bank='io')))
            v.resume_until(scan+28,timeout=30)
            row7=dict(registers=v.registers(),io=list(v.memory(0xdc00,0xdc03,bank='io')))
            v.resume_until(0x15c4,timeout=30)
            result['cases'].append(dict(keys=names,before=before,row0=row0,row7=row7,after=list(v.memory(options,options+6)),prev0=v.memory(labels['trainer_previous0'],labels['trainer_previous0'])[0],prev7=v.memory(labels['trainer_previous7'],labels['trainer_previous7'])[0]))
            (out/'diagnosis.json').write_text(json.dumps(result,indent=2)+'\n')
finally:
    result['closure']=v.close();(out/'diagnosis.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
