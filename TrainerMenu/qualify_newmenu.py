"""Run the existing Flimbo qualifications unchanged against the new-menu disks,
with the menu input helper exchanged for TrainerMenu/newmenu_input.py.

    python TrainerMenu/qualify_newmenu.py game  <qualify_ultimate_game args>
    python TrainerMenu/qualify_newmenu.py story <qualify_story_return args>
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tests'))
sys.path.insert(0, str(HERE))
import newmenu_input  # noqa: E402
sys.modules['frontend_input'] = newmenu_input

if __name__ == '__main__':
    suite = sys.argv.pop(1)
    module = __import__({'game': 'qualify_ultimate_game', 'story': 'qualify_story_return'}[suite])
    module.main()
