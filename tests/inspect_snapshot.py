import sys,time,json
from pathlib import Path
from hidden_vice import HiddenViceBinary
folder=Path(sys.argv[2]);folder.mkdir(parents=True,exist_ok=False)
with HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive']) as v:
    v.restore(Path(sys.argv[1]));print(v.banks,flush=True)
    for i in range(3):
        print(i,v.registers(),flush=True)
        print('dd00/d011/d018',v.memory(0xdd00,0xdd03,'io').hex(),v.memory(0xd011,0xd01b,'io').hex(),flush=True)
        (folder/f'ram-{i}.bin').write_bytes(v.memory(0,65535));v.screenshot(folder/f'screen-{i}.png')
        v.request(0xaa);time.sleep(3)
