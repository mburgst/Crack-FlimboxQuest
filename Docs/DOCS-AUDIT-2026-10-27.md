# Flimbos Quest game guide audit

The previous guide was an abridged summary: two short rules pages and one trainer page. The expanded guide has eight pages covering loading, navigation, original title controls, quest progression, movement, doors, the shop, items, treasure rooms and conversion trainers. It remains a newly written factual guide; the original animated story is available separately from the frontend.

Every page has 19 lines of at most 40 characters. Joystick left/right or up/down changes page; fire or D returns to the menu. Navigation wraps in both directions. `Source/game-docs.asm` assembles into a 6,557-byte frontend PRG ending at `$399b` exclusive, within its `$2000..$3fff` allocation. Native page rendering and navigation are checked by the frontend qualification suite.

## Original C64 price correction

The [Kixx instruction transcription](https://www.lemon64.com/doc/flimbos-quest/1388) gives weapon 300 and time 350. The unchanged C64 executable instead charges weapon 350 and time 300, and also specifies an invulnerability price of 250. The expanded guide follows the executable.

| Item | Original C64 price | Shop index | Dispatch |
|---|---:|---:|---|
| Super scroll | 2500 | 0 | `$2a2b` |
| Super weapon | 350 | 2 | `$2a42` |
| Scroll | 400 | 3 | `$2a1d` |
| Extra time | 300 | 4 | `$2a49` |
| Invulnerability | 250 | 5 | `$2a37` |

The BCD price bytes are at `$73bf..$73ca`; dispatch tables are at `$73cb..$73d6`. The weapon handler sets item bit 1, time adds to the timer, and invulnerability sets item bit 0. `Analysis/docs-original-code-audit.py` runs the original cost routine with a modeled balance of 5000, stopping before its sound/dispatch call. All five resulting balances match the table. This is a flat 6502 check of the original bytes, rather than a native shop presentation test. No prices or gameplay code were changed.

## Controls and sources

The original title keyboard scan at `$7aeb..$7b20` toggles `$6b` bit 7 for F1 and bit 0 for F3. The dispatcher at `$2a59..$2a6f` uses those bits for music and effects. Original gameplay pause code toggles `$32` bit 0; conversion trainer/menu controls come from their own source files.

Game-rule facts were checked against the original [System 3/Kixx transcription](https://www.lemon64.com/doc/flimbos-quest/1388). The [scan reference](https://retroshowcase.gr/manuals_games/computers/Flimbo%20s%20Quest.pdf) returned HTTP 403 during this update; it was not inspected. The accessible indexed transcription includes the full instructions. Other groups' cracked game bytes, trainers and scene documentation were not used.
