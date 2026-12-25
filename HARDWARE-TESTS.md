# Flimbo's Quest Ultimate NewMenu-r4: Testliste für echte Hardware

Dateien in `Dist/`: `FlimbosQuest-Ultimate-Krill-PAL-NewMenu-r4.d64` und `.d81`,
`FlimbosQuest-Ultimate-Krill-NTSC-NewMenu-r4.d64` und `.d81`. PAL-Diskette für PAL-C64,
NTSC-Diskette für NTSC-C64. Start: `LOAD"*",8,1` und `RUN`.

## Vor dem Test bitte notieren

- C64-Modell und Board (z. B. Brotkasten 250407, C64C 250469), PAL oder NTSC
- SID: 6581 oder 8580
- Laufwerk: 1541, 1541-II, 1571, 1581, SD2IEC, Pi1541, Ultimate/1541U, Kung Fu Flash o. ä., mit Firmware
- Steckmodule oder Speeder (JiffyDOS, Action Replay, Final Cartridge): besser ohne testen, sonst angeben
- Joystick in Port 2

Jede Zeile: **OK**, **Fehler** (was genau, ab welchem Bildschirm) oder **nicht getestet**.
Bei Fehlern hilft ein Handyfoto vom Bildschirm und die Angabe, ob ein Neustart mit
ausgeschaltetem Laufwerk hilft. Zum Speichern eine **beschreibbare Kopie** der Diskette nehmen,
nie das einzige Exemplar.

## 1. Laden und Menü

- [ ] Kaltstart lädt bis zum Trainermenü
- [ ] Menütasten T, 1 bis 7, D reagieren je einmal pro Druck
- [ ] F3 zeigt die animierte Geschichte, zurück mit Joystick unten oder RUN/STOP
- [ ] D: alle acht Anleitungsseiten, zurück mit Feuer, RETURN, D, RUN/STOP oder ←

## 2. Spiel

- [ ] F1 startet, Welt 1 spielbar, Musik und Effekte normal
- [ ] Mit Trainer an: F1, F3, F5, F7, C=, SPACE schalten; RETURN vervollständigt das Zauberwort,
      ← springt zur nächsten Welt; jede Welt lädt ohne Hänger
- [ ] Mit ← bis Welt 7 und mit RETURN plus Tür zu Ende spielen: Schluss-Geschichte erscheint
- [ ] Startwelt im Menü (Taste 7) auf 4 stellen: Spiel beginnt in Welt 4
- [ ] Trainer aus: Spiel läuft wie das Original, Trainertasten ohne Wirkung

## 3. Sonderfälle

- [ ] SD2IEC oder Modul: der Lader fällt auf KERNAL zurück, Spiel läuft trotzdem
- [ ] D81 auf einer echten 1581
- [ ] NTSC-C64 mit der NTSC-Diskette: Musik und Spieltempo wie auf PAL
