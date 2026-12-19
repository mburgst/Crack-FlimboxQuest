# Flimbo's Quest trainer and documentation research

Checked 25 October 2026. Only public release metadata, comments and screenshots
were inspected. No cracked game image, trainer code, patch bytes, graphics or
scene documentation program was downloaded or reused.

## Trainer features established by primary release evidence

The clearest primary evidence is the published trainer-menu screenshot of
[CSDb release 254033](https://csdb.dk/release/?id=254033&show=all), a January 1992
historical +5 recrack. Its [screenshot](https://csdb.dk/gfx/releases/254000/254033.png)
offers lives, time, shop credit, a combined invulnerability/long-shot option, and
rapid fire. Splitting the combined option gives six independently useful effects.
The screenshot was viewed for its option descriptions, not retained as an asset.

| Independent option | Scope for a new original-derived implementation |
|---|---|
| Unlimited lives | Prevent the normal life counter from running out; distinguish this from preventing every cause of death. |
| Unlimited time | Stop the rescue countdown; retain a valid display and support turning it off again. |
| Unlimited shop credit | Make purchases affordable and avoid money loss; test every shop item and entry/exit. |
| Invulnerability | Protect against ordinary enemies; independently establish what happens at pits and other environmental hazards. |
| Long-range/super weapon | Preserve the stronger weapon separately from invulnerability and normal pickup expiry. |
| Rapid fire | Shorten the original firing restriction while respecting projectile slots and animation state. |

[Illusion/ATC +6F](https://csdb.dk/release/?id=6331&show=all) credits Sauron's
trainers and Pudwerx's NTSC adaptation. Its public screenshot is gameplay and
does not itself list the six option labels. The +6 suffix alone should not be
used to claim exact options. A contemporary IDE64 review in
[Commodore Scene 2003, printed page 76](https://www.commodorescene.org.uk/downloads/cs2003.pdf)
independently describes the same six effects in an Illusion-derived IDE64
adaptation. Search indexing exposes that page; its current direct PDF URL
returned 404, so the live CSDb menu screenshot is the stronger current evidence.

[Lurid & Tricycle +2H/+SCPU](https://csdb.dk/release/?id=26497&show=all) is not
a feature superset: its production note says three trainers and the NTSC fix
were removed while a high-score saver was added. The exact remaining trainer
labels are not documented on its public release page.

The [EDK/SAM EasyFlash author's comment](https://csdb.dk/release/?id=140789&show=all)
documents JOY2-down intro skipping and C= level skipping inside the shop.
These are feature ideas only; no implementation was inspected. For this project,
the user's requested C64 left-arrow key should request level completion through
the original transition machinery. It is distinct from the shifted cursor key.

Starting-level selection, an initial-lives selector, immediate completion-word
assistance and a separate hotkey-enable switch are reasonable new practice
features. No inspected CSDb menu proves those were historical Flimbo options.
They must be labelled as this conversion's independently implemented additions.
High-score persistence, NTSC adaptation and drive adaptations are separate
features rather than trainers.

## Bug reports and release claims

No confirmed original-game bug fix was identified in the inspected primary
release notes. This does not prove the original is bug-free.

| Evidence | Classification and regression to run |
|---|---|
| [Holocaust +3, CSDb 44268](https://csdb.dk/release/?id=44268&show=all), marked Broken; Didi's 2020 goof report | That crack crashes on shop entry with its credits trainer enabled. This is a trainer/adaptation defect, not an established original bug. Test entry, exit, item purchases, insufficient-money paths and level changes with each credit setting. |
| [Solo1870's 12 September 2026 Multiload64 report](https://www.lemon64.com/forum/viewtopic.php?p=1114823) | The EasyFlash adaptation crashed on death after watching its intro; the author identifies incorrect stack context on leaving the intro. Test story/intro exit to game, then death/restart and game over. Do not copy the posted patch: the original stack contract must be established from our own capture/code. |
| [Genesis Project +4, CSDb 50813](https://csdb.dk/release/?id=50813&show=all), proper 100% | This is a release-completeness claim, not a documented original-game fix or proof of our extraction. |
| [Illusion/ATC +6F](https://csdb.dk/release/?id=6331&show=all) | A credited NTSC game adaptation is real historical scope, but its patch details were not inspected. A PAL game's correctness on NTSC cannot be inferred from an NTSC-capable loader. |

## Explicit Nostalgia and Remember check

The live [Flimbo release search](https://csdb.dk/search/?seinsel=releases&search=Flimbo&all=1)
lists 57 records including imports, previews, music and tools. None is credited
to Nostalgia or Remember. Their full CSDb group inventories were checked too:

- [Nostalgia group 146](https://csdb.dk/group/?id=146&sort=alpha): 588 release
  links in the returned page, no occurrence of Flimbo.
- [Remember group 248](https://csdb.dk/group/?id=248&sort=alpha): 486 release
  links in the returned page, no occurrence of Flimbo.
- Nostalgia's own [Games](https://www.n0stalgia.org/common/pages/releases.php?section=games),
  [Misc. Games](https://www.n0stalgia.org/common/pages/releases.php?section=Misc.+Games)
  and [EasyFlash](https://www.n0stalgia.org/common/pages/releases.php?section=easyflash)
  lists contain no Flimbo entry. Its homepage's newest displayed news is 2024,
  so the live CSDb inventory is useful additional coverage.
- [Demozoo's reproduction of Remember's 2012 numbered catalogue](https://demozoo.org/pages/remember-releases/)
  contains no Flimbo entry. The old remember64.de direct site timed out; this
  archived catalogue is supporting evidence rather than a current group site.

No Nostalgia/Remember Flimbo release or associated bug-fix note was substantiated.
Do not invent one from those groups' general reputation for thorough releases.

## Original instructions and factual documentation draft

An [original five-page instruction scan](https://retroshowcase.gr/manuals_games/computers/Flimbo%20s%20Quest.pdf)
is accessible. [Lemon64's Kixx inlay transcription](https://www.lemon64.com/doc/flimbos-quest/1388)
identifies its provenance and original System Three copyright. These are sources
for newly written instructions, not scene-group documentation to import.
The implemented guide is in `Source/game-docs.asm`, with a readable host copy
in `Docs/GAME-GUIDE.txt`. It combines concise, newly written factual game
instructions with our own loading, trainer and story-return controls. Native
frontend qualification verifies all three guide pages and their text bounds.

The scan and transcription remain copyrighted source references; no complete
manual transcription or PDF copy is included by this research. This is
not a licence statement for the original manual. Item prices should be read
from this disk's own shop tables before documenting them as this build's prices.
