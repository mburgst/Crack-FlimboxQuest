# Full qualification of the NewMenu-r4 disks (W key), then the W key itself. Hidden VICE.
cd "$(dirname "$0")/.."
export FLIMBO_MENU_BUILD=Build/Guide
Q=Build/Guide/qual
P=Build/Guide/PAL/FlimbosQuest-Ultimate-Krill-PAL-NewMenu-r4
N=Build/Guide/NTSC/FlimbosQuest-Ultimate-Krill-NTSC-NewMenu-r4
KP="--build-folder Build/Guide/Krill-PAL --video pal"; KN="--build-folder Build/Guide/Krill-NTSC --video ntsc"
mkdir -p $Q
run() { n=$1; s=$2; o=$3; shift 3
  if python TrainerMenu/qualify_newmenu.py $s $o $Q/$n "$@" > $Q/$n.txt 2>&1; then echo "RESULT $n PASS"; else echo "RESULT $n FAIL"; fi; }
run pal-yes game --folder --image $P.d64 $KP --trainers yes --options 101010 --start-world 3 &
run ntsc-yes game --folder --image $N.d64 $KN --trainers yes --options 010100 --start-world 6 &
run pal-no game --folder --image $P.d64 $KP --trainers no &
run ntsc-no game --folder --image $N.d64 $KN --trainers no &
wait
run pal-story story --out --image $P.d64 $KP --trainers yes &
run ntsc-story story --out --image $N.d64 $KN --trainers no &
run pal-1581 game --folder --image $P.d81 $KP --drive-type 1581 --trainers yes --options 111111 --start-world 2 &
run ntsc-1581 game --folder --image $N.d81 $KN --drive-type 1581 --trainers no &
run pal-fallback game --folder --image $P.d64 $KP --fallback --fallback-true-drive --trainers yes --options 100000 --start-world 1 &
wait
python TrainerMenu/test_wordkey.py pal & python TrainerMenu/test_wordkey.py ntsc & wait
