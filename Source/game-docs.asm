; Newly written factual C64 game guide and conversion controls.
; Source instructions: https://www.lemon64.com/doc/flimbos-quest/1388
; Gameplay facts condensed; no full manual or outside scene docs are copied.
; Original title sound keys, shop BCD prices and dispatches independently
; checked in unchanged resource13. See Docs/DOCS-AUDIT-2026-10-27.md.
; Every page has exactly19 zero-terminated lines, at most40 characters each.

doc_page_count = 8
doc_pages_lo !byte <doc_getting_started,<doc_quest,<doc_controls,<doc_shop,<doc_goodies,<doc_availability,<doc_trainers,<doc_practice
doc_pages_hi !byte >doc_getting_started,>doc_quest,>doc_controls,>doc_shop,>doc_goodies,>doc_availability,>doc_trainers,>doc_practice

doc_getting_started
!text "GETTING STARTED / GUIDE PAGES",0
!text "",0
!text "Choose the PAL or NTSC disk for the C64.",0
!text "Load its first file, then RUN.",0
!text "Joystick port 2. FIRE at title starts.",0
!text "F1: MUSIC ON/OFF (ORIGINAL TITLE)",0
!text "F3: EFFECTS ON/OFF (ORIGINAL TITLE)",0
!text "RUN/STOP: PAUSE / RESUME (IN GAME)",0
!text "Hold SPACE on RUN for KERNAL loading.",0
!text "In this menu: F1 game, F3 story, D docs.",0
!text "Story: DOWN or RUN/STOP returns here.",0
!text "",0
!text "DOCS: JOYSTICK LEFT/RIGHT = PAGE.",0
!text "Joystick UP/DOWN also changes page.",0
!text "FIRE or D returns to the menu.",0
!text "Pages wrap from the last to the first.",0
!text "",0
!text "Rules, items, shop and trainer help",0
!text "continue on the following pages.",0

doc_quest
!text "YOUR QUEST / SCROLLS",0
!text "",0
!text "Rescue Pearly through seven worlds.",0
!text "The status portrait identifies the",0
!text "scroll species; its carrier flashes.",0
!text "Shoot it; bring the scroll to Dazz.",0
!text "",0
!text "SCROLL       ONE SPELL LETTER",0
!text "SUPER SCROLL COMPLETE SPELL WORD",0
!text "",0
!text "Complete the word, then find an exit.",0
!text "Later worlds need longer words.",0
!text "",0
!text "Carry one object: another replaces it.",0
!text "Money and potions are exceptions.",0
!text "",0
!text "The shop displays delivered letters",0
!text "and your heart-colour collection.",0
!text "",0

doc_controls
!text "MOVEMENT / DOORWAYS",0
!text "",0
!text "JOYSTICK LEFT/RIGHT   MOVE",0
!text "JOYSTICK UP           JUMP",0
!text "JOYSTICK DOWN         DROP A PLATFORM",0
!text "FIRE                  SHOOT",0
!text "DOWN + FIRE           DUCK",0
!text "",0
!text "Stand at an entrance and push UP.",0
!text "Try doors and caves; some hide rooms.",0
!text "Only one shop per world: note its door.",0
!text "",0
!text "Duck to search for hidden scrolls.",0
!text "",0
!text "RUN/STOP pauses and resumes gameplay.",0
!text "",0
!text "Watch the timer and remaining lives.",0
!text "",0
!text "",0

doc_shop
!text "DAZZ'S SHOP / ORIGINAL C64 PRICES",0
!text "",0
!text "Joystick selects; FIRE buys.",0
!text "Scrolls/hearts deposit on entry.",0
!text "A crossed icon means already owned.",0
!text "",0
!text "ICONS: LEFT COLUMN / RIGHT COLUMN",0
!text "SUPER SCROLL       / SCROLL",0
!text "EXIT SHOP          / EXTRA TIME",0
!text "SUPER WEAPON       / INVULNERABILITY",0
!text "",0
!text "SUPER SCROLL          2500",0
!text "SCROLL                 400",0
!text "SUPER WEAPON           350",0
!text "EXTRA TIME             300",0
!text "INVULNERABILITY        250",0
!text "",0
!text "Prices verified in original C64 code.",0
!text "Insufficient cash prevents a purchase.",0

doc_goodies
!text "ITEMS / HEARTS / TREASURE",0
!text "",0
!text "Super weapon: longer, stronger shots.",0
!text "Extra time extends the countdown.",0
!text "Invulnerability: temporary protection.",0
!text "Green face; flashing warns it is ending.",0
!text "",0
!text "A heart-colour set earns a life.",0
!text "Shoot hearts to change their colour.",0
!text "",0
!text "Treasure rooms: touch coins to collect.",0
!text "Wait for a higher-value colour.",0
!text "Jump past lesser coins to reach it.",0
!text "High value lasts until collection.",0
!text "",0
!text "Time keeps running: do not linger.",0
!text "",0
!text "Mutants can also drop shop items.",0
!text "",0

doc_availability
!text "TRAINER QUESTIONS / INITIAL STATE",0
!text "",0
!text "First: TRAINERS AVAILABLE? YES / NO.",0
!text "NO keeps normal game rules.",0
!text "NO disables ALL trainer hotkeys,",0
!text "including dedicated LEFT-ARROW skip.",0
!text "NO also resets the starting world.",0
!text "",0
!text "YES asks SIX SEPARATE YES/NO questions.",0
!text "Each answer sets that trainer's state",0
!text "at the beginning of the game.",0
!text "",0
!text "An individual NO means initially OFF.",0
!text "With availability YES, its hotkey can",0
!text "still enable that effect during play.",0
!text "",0
!text "Use Y/N, or joystick LEFT/RIGHT + FIRE.",0
!text "The review menu lets you change choices.",0
!text "All six effects default OFF.",0

doc_trainers
!text "IN-GAME TRAINER KEYS",0
!text "",0
!text "F1  INFINITE LIVES        TOGGLE",0
!text "F3  INFINITE TIME         TOGGLE",0
!text "F5  FREE SHOP PURCHASES   TOGGLE",0
!text "F7  INVULNERABILITY       TOGGLE",0
!text "C=  LONGER SHOOTING RANGE TOGGLE",0
!text "S   RAPID/AUTOMATIC FIRE  TOGGLE",0
!text "",0
!text "LEFT-ARROW: NEXT WORLD / ENDING",0
!text "",0
!text "These keys work only with availability",0
!text "YES and during normal eligible play.",0
!text "Release before pressing again.",0
!text "Holding a key does not repeat toggles.",0
!text "",0
!text "C= means the Commodore key.",0
!text "LEFT-ARROW is the dedicated C64 key,",0
!text "not a cursor-left combination.",0

doc_practice
!text "PRACTICE / EFFECT DETAILS",0
!text "",0
!text "START WORLD selects worlds 1-7.",0
!text "Availability NO always starts world 1.",0
!text "",0
!text "Enable free purchases BEFORE the shop.",0
!text "This preserves the genuine cash balance.",0
!text "Hold joystick FIRE for automatic shots.",0
!text "Long range and rapid fire are separate.",0
!text "",0
!text "Invulnerability blocks new contact",0
!text "damage; lives and time are independent.",0
!text "",0
!text "LEFT-ARROW follows the original world",0
!text "transition. After world 7 it reaches",0
!text "the ending, then returns to world 1.",0
!text "",0
!text "Use FIRE at the ending's prompt to",0
!text "continue after the ending.",0

