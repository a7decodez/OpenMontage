#!/bin/bash
# Renders the film's plates (image + depth + camera) one after another. Free: Blender Cycles on the local CPU.
# Usage: film/render_plates.sh [name ...]   (no names = all). Never overwrites a finished plate.
cd "$(dirname "$0")/.." || exit 1
S=${SAMPLES:-112}; R=${RES:-1296}; OUT=${OUT:-film/plates}
B=blender/scripts
declare -A JOB=(
 [bed_wide]="SHOT=wide $B/s1_bedroom_b01.py"
 [bed_face]="SHOT=face EYE_OPEN=1 $B/s1_bedroom_b01.py"
 [bed_eye]="SHOT=eye $B/s1_bedroom_b01.py"
 [bed_mild_on]="SHOT=mild LAMP=on $B/s1_bedroom_b01.py"
 [bed_mild_off]="SHOT=mild LAMP=off $B/s1_bedroom_b01.py"
 [bed_face_b1]="SHOT=face BREATH=1 EYE_OPEN=1 $B/s1_bedroom_b01.py"
 [bed_wide_b1]="SHOT=wide BREATH=1 $B/s1_bedroom_b01.py"
 [dream_wide]="SHOT=wide $B/s2_character_b03.py"
 [dream_mcu]="SHOT=mcu $B/s2_character_b03.py"
 [dream_clock]="SHOT=clock CLOCK_STEP=0 $B/s2_character_b03.py"
 [dream_back]="SHOT=back $B/s2_character_b03.py"
 [sci_full]="$B/s3_science_b06.py"
 [sci_low]="B_LOW=1 $B/s3_science_b06.py"
 [brain_off]="AMBER=0 $B/s4_brain_b04.py"
 [brain_on]="AMBER=1 $B/s4_brain_b04.py"
 [brain_open]="AMBER=0 BRAIN_CAM=open $B/s4_brain_b04.py"
 [crowd]="$B/s5_crowd_b05.py"
 [crowd_top]="CROWD_TOP=1 $B/s5_crowd_b05.py"
 [bed_face_xray]="SHOT=face EYE_OPEN=1 XRAY=1 XR_UP=0.065 XR_BACK=0.115 XR_SIZE=0.130 $B/s1_bedroom_b01.py"
 [dream_hero_bg]="SHOT=hero EYES=open LAYER=bg $B/s2_character_b03.py"
 [dream_hero_fg0]="SHOT=hero EYES=closed LAYER=fg $B/s2_character_b03.py"
 [dream_hero_fg1]="SHOT=hero EYES=open LAYER=fg $B/s2_character_b03.py"
 [brain_v3]="BLENS=28 $B/s4_brain_v3.py"
 [brain_v3_pfc]="BLENS=28 BR_PFC=1 $B/s4_brain_v3.py"
 [dream_hero2_bg]="SHOT=hero HERO_CAM=0.95,-1.55,1.25 HERO_AIMZ=1.28 HERO_AIMX=-0.12 HERO_LENS=56 HAIR_HANG=0.55 EYES=open LAYER=bg $B/s2_character_b03.py"
 [dream_hero2_fg0]="SHOT=hero HERO_CAM=0.95,-1.55,1.25 HERO_AIMZ=1.28 HERO_AIMX=-0.12 HERO_LENS=56 HAIR_HANG=0.55 EYES=closed LAYER=fg $B/s2_character_b03.py"
 [dream_hero2_fg1]="SHOT=hero HERO_CAM=0.95,-1.55,1.25 HERO_AIMZ=1.28 HERO_AIMX=-0.12 HERO_LENS=56 HAIR_HANG=0.55 EYES=open LAYER=fg $B/s2_character_b03.py"
 [bed_eye]="SHOT=eye ANIME_STRANDS=0 $B/s1_bedroom_b01.py"
 [bed_glass_near]="SHOT=glass FOCUS=glass FSTOP=2.0 $B/s1_bedroom_b01.py"
 [bed_glass_far]="SHOT=glass FOCUS=face FSTOP=2.8 $B/s1_bedroom_b01.py"
)
ORDER="dream_hero_bg dream_hero_fg0 dream_hero_fg1 bed_face_xray brain_v3 bed_glass_near bed_glass_far bed_wide bed_wide_b1 bed_face bed_face_b1 bed_eye bed_mild_on bed_mild_off dream_wide dream_mcu dream_clock dream_back sci_full sci_low brain_off brain_on brain_open crowd"
for n in ${@:-$ORDER}; do
  [ -f "$OUT/$n.png" ] && { echo "skip $n (exists)"; continue; }
  set -- ${JOB[$n]}; envs=(); while [[ "$1" == *=* ]]; do envs+=("$1"); shift; done
  [ -f "$1" ] || { echo "missing script for $n"; continue; }
  t0=$(date +%s)
  env PLATE=1 "${envs[@]}" blender -b --python "$1" -- --samples $S --res $R --out "$OUT/$n.png" > "$OUT/$n.log" 2>&1
  echo "$n $(( $(date +%s) - t0 ))s $(grep -c WROTE $OUT/$n.log)" | tee -a $OUT/times.txt
done
