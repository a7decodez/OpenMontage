#!/bin/bash
# v7 master revision: every character plate re-rendered with the v7 materials (draped jersey folds, warmer strands),
# a natural pillow close-up instead of the giant eye, a new three-quarter dream shot for 41.7 s (no repeat of 10.1 s).
cd /home/user/projects/lucid-dreaming
S=16
act() {  # shot act times...
  shot=$1; name=$2; shift 2; d=film/plates_v3/act_$name; mkdir -p $d; i=0; rm -f $d/times.tmp
  for t in "$@"; do
    f=$(printf "%s/k%02d.png" $d $i)
    [ -f "$f" ] || env PLATE=1 SHOT=$shot ACT=$name ACT_T=$t blender -b --python blender/scripts/s2_character_b03.py -- --samples $S --res 1440 --out $f > ${f%.png}.log 2>&1
    echo "$i $t" >> $d/times.tmp; i=$((i+1))
  done
  sort -n -u $d/times.tmp > $d/times.txt; echo "act $name done $(TZ=Asia/Kolkata date +%H:%M)"
}
# wake keys first (the opening), held times from v6h
d=film/plates_v3/act_wake; mkdir -p $d; i=0
for v in 0 0.12 0.40 0.70 0.92 1.0; do
  f=$(printf "%s/k%02d.png" $d $i)
  [ -f "$f" ] || env PLATE=1 SHOT=eye ANIME_STRANDS=0 EYE_OPEN=$v blender -b --python blender/scripts/s1_bedroom_b01.py -- --samples 20 --res 1440 --out $f > ${f%.png}.log 2>&1
  i=$((i+1))
done
cp film/_v3/v6h_plates/act_wake/times.txt $d/times.txt; echo "wake done $(TZ=Asia/Kolkata date +%H:%M)"
env SAMPLES=16 RES=1440 OUT=film/plates_v3 bash film/render_plates.sh dream_hero2_bg dream_hero2_fg0 dream_hero2_fg1 dream_hero_bg dream_hero_fg0 dream_hero_fg1
env SAMPLES=20 RES=1440 OUT=film/plates_v3 bash film/render_plates.sh bed_eye bed_face bed_face_b1 bed_mild_on bed_mild_off bed_wide bed_wide_b1 dream_wide
env SAMPLES=16 RES=1440 OUT=film/plates_v3 bash film/render_plates.sh bed_glass_near bed_glass_far
act mcu realise 11.10 11.60 12.10 12.50 12.80 13.10 13.20 13.30 13.40 13.50 13.60 13.70 13.80 13.90 14.00 14.10 14.20 14.30 14.60 15.05
act clock check 38.05 38.50 38.90 39.30 39.70 40.10 40.45 40.80 41.20 41.75
act back turn 50.55 50.95 51.10 51.25 51.40 51.55 51.70 51.85 52.00 52.20 52.50 52.80 53.50 54.35
act wide fly 54.30 55.20 56.10 56.50 56.62 56.73 56.85 56.95 57.03 57.11 57.20 57.32 57.43 57.55 57.67 57.78 57.90 58.02 58.13 58.25 58.37 58.48 58.60 58.90 56.56 56.68 56.79 56.90 56.99 57.07 57.15 57.26
echo "plates done $(TZ=Asia/Kolkata date +%H:%M)"
python3 film/build/v3/keyword_lock_check.py film/_v3/timeline_v6pre_wake.py film/timeline.py | tail -1
F=film/build/v3
for c in "c1 0:590" "c2 590:1180" "c3 1180:1767"; do set -- $c
  python3 film/build_film.py --frames $2 --out $F/$1.mp4 > $F/$1.log 2>&1; echo "$1 $(tail -1 $F/$1.log) $(TZ=Asia/Kolkata date +%H:%M)"; done
printf "file 'c1.mp4'\nfile 'c2.mp4'\nfile 'c3.mp4'\n" > $F/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $F/list.txt -c copy $F/picture.mp4
ffmpeg -y -loglevel error -i $F/picture.mp4 -i film/build/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart film/out/review_preview_full_v7.mp4
echo "preview done $(TZ=Asia/Kolkata date +%H:%M)"
