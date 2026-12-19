@echo off
setlocal
cd /d "%~dp0"
python tools\audit_nib.py
if errorlevel 1 exit /b 1
python tools\audit_original.py "Original\flimbos_quest[system3_1990].g64" --out Analysis\Extracted\flimbos_quest-trailer-audit
if errorlevel 1 exit /b 1
python tools\resources.py --depack
if errorlevel 1 exit /b 1
python tools\build_bitfire.py
if errorlevel 1 exit /b 1
python tools\build_bitfire.py --config Source\bitfireconfig-game.inc --out Build\BitfireGame --skip-d64write
if errorlevel 1 exit /b 1
python tools\build_extracted_disk.py
if errorlevel 1 exit /b 1
python tools\build_game.py
if errorlevel 1 exit /b 1
python tools\verify_game_disk.py
if errorlevel 1 exit /b 1
python tools\build_ultimate.py --video pal
if errorlevel 1 exit /b 1
python tools\verify_game_disk.py --disk Dist\FlimbosQuest-Ultimate-PAL.d64 --manifest Build\Regional-PAL\manifest.json --out Analysis\regional-pal-disk-audit.json
if errorlevel 1 exit /b 1
python tools\build_ultimate.py --video ntsc
if errorlevel 1 exit /b 1
python tools\verify_game_disk.py --disk Dist\FlimbosQuest-Ultimate-NTSC.d64 --manifest Build\Regional-NTSC\manifest.json --out Analysis\regional-ntsc-disk-audit.json
if errorlevel 1 exit /b 1
echo Build and disk verification completed. Native qualification is separate.
