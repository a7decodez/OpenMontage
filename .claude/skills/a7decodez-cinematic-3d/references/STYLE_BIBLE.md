# A7DECODEZ STYLE BIBLE (cinematic 3D documentary)

Source of truth: the approved production **Lucid Dreaming** (A7Decodez, 9:16, 58.88 s), approved by the owner on
2026-12-16 as version **v7d** and exported as `projects/lucid-dreaming/film/out/lucid_dreaming_final_9x16.mp4`.
Everything below is taken from that project's files (`film/REVISION_V3.md`, `film/REVISION_V7_AUDIT.md`,
`film/MOTION_GRAPHICS.md`, `film/SCIENCE.md`, `film/timeline.py`, `film/build_film.py`, `film/sound.py`) and from the
owner's own review notes. It is the only production with a recorded approval history in this skill. Do not treat an
early draft (v0 to v7c) as the reference: the "Rejected" column says what the owner turned down.

Update this file after every approved production: add what was approved, quote what was rejected, never invent.

---

## 1. Non-negotiables (the owner's standing rules)

| Rule | Owner's words / record |
|---|---|
| Completely free | "I want this project to remain completely FREE. Do not top up fal.ai or use any paid API." Blender Cycles on the CPU, local Whisper, CC0 / Pixabay / owner sound only. fal.ai is connected but paid: never use it without an explicit request. |
| Narration is the master and is LOCKED | "Do not edit, trim, stretch, compress, regenerate, replace, or re-record it… Preserve its original timing and position." Read it with ffmpeg only; check its md5 before and after every build. |
| English keywords are LOCKED once approved | "Do not delete… rewrite, paraphrase, rename, or replace any keyword. Do not translate keywords into Hindi… Do not introduce full subtitles." Typography, motion and position may improve; wording, order and onset may not. Compare against the locked sheet before every render. |
| Approval is mandatory | "DO NOT FINAL-RENDER WITHOUT MY EXPLICIT APPROVAL." Full-length preview first, then stop. |
| Preserve everything | "Preserve the existing project, prompts, storyboard and production files. Do not overwrite anything." Back up a file before editing it (`_vN/` folders). |
| Science honesty | Separate established findings from artistic visualisation. Never invent anatomy, results, percentages or claims. |
| Efficiency | The owner has limited usage: test one frame before a batch, give time estimates in **IST**. |
| Quality bar | "I want the quality to be like zackdfilms" (reference for polish and clarity, not a look to copy). |

## 2. Approved look (v7d)

**Format:** 1080x1920, 30 fps, H.264 CRF 16 (yuv420p, faststart), AAC 320 kbps 48 kHz, integrated -14.0 LUFS, true
peak -1.0 dBTP. Frame count = round(narration duration x 30).

**Palette:** midnight blue, charcoal, violet and cyan. **Amber marks awareness only** (AWARE, RECOGNISE, the ~3x
result, COMMENT, the palm glow). One accent colour per idea.

**Grades (per world, from `build_film.py` GRADES):**

| World | Exposure | Saturation | Gain (B,G,R) | Lift | Contrast | Use |
|---|---|---|---|---|---|---|
| night (reality) | 0 | 0.88 | 1.00 0.98 0.96 | 0.012 | 1.06 | the bedroom |
| night_dark | -0.7 | 0.66 | 1.03 0.98 0.92 | 0.008 | 1.10 | lamp off, dips |
| dream | 0 | 0.86 | 0.95 0.97 1.02 | 0.014 | 1.05 | dream world, soft Orton glow 0.18 (0.40 was rejected) |
| brain / data / lab (science) | 0 | 1.05 / 0.80 / 1.00 | neutral | 0.010 | 1.06-1.08 | 3D brain, crowd data, lab |

Finish on every frame: bloom from highlights above 0.74 only, faint anamorphic streak, a gentle vignette (0.32 at the
corners), 0.12 % chromatic offset, a soft highlight shoulder, fine grain. No crushed blacks (lift >= 0.008), no
clipped whites (shoulder above 0.85), no heavy sharpening (one light unsharp pass), no heavy glow or vignette.

**Rendering:** Blender Cycles on CPU, plates at 1440 px wide (framed back to 1296 with `kfix`), 16-20 samples with
the OpenImageDenoise albedo and normal passes, pixel filter 1.0. Each plate writes PNG + depth EXR + camera JSON so
the edit can move a 2.5D camera through it. Acting = rendered key poses blended with DIS optical flow (an eyelid
opening uses a smoothstep dissolve instead: flow tears it).

**Lenses that were approved:** 65 mm f/5.6 natural close-up (head on the pillow), 56 mm aimed to keep a gesture in
frame, 85 mm f/3.2 focused on the eye for an object study, 60 mm hero. Wider when hands carry the story.

## 3. Character (approved after many rejections)

| Approved | Rejected (owner's words) |
|---|---|
| Free VRM model (VRM Public License), physical Cycles shading: warm subsurface skin (0.20) with fine mottling, wet corneas, irises 10 % smaller | "Do not make the face of the character weird looking unnatural." |
| Gaze always on the object of attention, irises visible (never rolled under the lids) | Blank or rolled-up eyes in three shots |
| Small expressions only: relaxed lids, slight brow lift, soft smile. No wide stare | "Some mistakes are still there such as face is weird looking sometimes." |
| Hands from the rig's own roll, natural finger bend; an object REST in the palm, not hover beside it | "Bro why making unnatural hands and body features"; "at 45s her hand parts are missing" (cropped by the frame); the clock "looks a bit incomplete" (it hovered) |
| Long hair hangs with gravity (HAIR_HANG 0.55, leaning 0.4 back so tips stay outside the shirt); the fringe left alone | "unnatural hair movements" (rigid hair swung out as one sheet); "fix the hair poking through her shirt" |
| Hair with strand-to-strand tone; for eye close-ups, sculpted hair without the strand layer (strands read as scratches there) | Helmet-like hair; scratchy strands |
| Clothes: draped jersey with soft vertical folds, weave variation | Flat, painted-looking clothes |
| Face kept away from the frame edge in dream shots (the edge haze washes and warps it) | "At around 53s fix the girl face it doesn't look natural" |
| A gentle rim light on the face (0.45 when she turns toward camera) | A rim at full power washed her face white |

Honest limit to state every time: a free stylised model can look polished, not photoreal.

## 4. Camera and composition

- Every shot moves: a slow time-based drift under every move; push-ins are gentle (zoom 1.00 to 1.18 over a shot,
  not 1.30). No shot holds one framing longer than about 4 s without a new development.
- Purposeful moves only: rack focus to compare (baseline to practice column), orbit to explain (3D brain), crane to
  end (lake up to the moon), dolly-in for a question. Beat "punches" (a small zoom) land on spoken numbers.
- 9:16 safe area: 80 px side margins, clear of the top 180 px and bottom 300 px (Shorts UI). Faces and hands inside it.
- Rejected: a giant eye macro filling the frame ("giant eye shot"); a face that grows to fill the frame in a
  transition; the same hero shot used twice ("duplicate character appearances"); an 8 s hold on one framing; a
  13 s look-up that warped her face; a "too blurry" dream close-up at 3.3 s.

## 5. Transitions (approved set; each one is motivated)

| Approved transition | Where it worked | Why |
|---|---|---|
| Hard cut on a word or a breath | 2.50, 4.33, 10.10, 11.17, 54.32 | the cleanest join; replaced every transition that doubled a face |
| Dive into the head (x-ray to 3D brain) | 6.12 | continuity: the brain she carried becomes the subject |
| Stars dissolve 0.4 s | 8.12 | dream world opens; keep it short (longer showed her ghosted inside the brain) |
| Lid-bloom 0.7-0.8 s | 15.02, 38.10 | eyes close, light blooms, the next world emerges |
| Whip 0.4 s | 18.32 | energy into the study |
| Data-fly 0.6 s | 22.55 | the camera rises with the data points: object continuity |
| Light-bar 0.6 s | 26.36 | the lab's own light wipes in |
| Graphic wipe 0.45 s | 33.04 | the technique card enters; keep it short so it does not cross a face |
| Dark cut (dip) 0.56-0.7 s | 37.00, 45.96 | time passes; lamp off |
| Flare 0.5 s | 41.73 | light out of the clock into the lucid moment |
| Window 0.9 s | 50.62 | through the bedroom window into the dream lake |

Rejected: the "portal" (an oversized face in a white circle), the spin swirl ("unnatural"), the rack-focus transition
that showed a blurred big head over her full figure, the face-locked push that showed two faces.

## 6. Typography and keywords (approved design system, `film/graphics.py`)

- One family: **Inter Display** (titles, numbers) and **Inter** (labels), all capitals, tracked wide (0.06-0.16).
- Colours: bone (255,250,238-ish) for words, a cool grey for labels, cyan for science lines, amber for awareness only.
- Sizes (px at 1080 wide): key 96, title 90, mid 70, tech 84, numbers 124 / year 164, labels 38 and 31.
- Motion: each glyph enters blur to sharp while its tracking settles (~0.3 s) and leaves the same way (0.32 s) when its
  idea ends. Rules draw from the centre. Nothing bounces.
- A keyword never appears before its word is spoken (measured onset, within 90 ms of Whisper); where Hindi and English
  order differ, each English word waits for its own Hindi word; spelled acronyms appear one letter per spoken letter;
  each word leaves before the next idea's first keyword.
- Science labels pinned to 3D points through the plate camera, so they move with the shot.
- English only. A keyword is a word the narration says (or its English term), never a claim it does not make.

## 7. Sound (approved mix)

- A dark, suspenseful synthesised score (drones, a heartbeat under the study, a clock that cannot keep time, risers
  into reveals, silence on "नहीं"), plus recorded effects (CC0 / Pixabay Content Licence). One sound per transition
  kind, placed on its visual event. Music ducks under speech: the bed sits about 21 dB under the voice in the speech
  band; no masking window closer than 8 dB.
- Final: -14.0 LUFS integrated, -1.0 dBTP, narration untouched underneath.
- Licences recorded in the project (sound.py docstring); the A7-Sfx-kit repository was empty, so nothing came from it.

## 8. Science visualisation (approved approach)

- Brain: a true 3D model with an orbiting camera, lobes divided along real sulci, the PFC lit and labelled
  "PRELIMINARY fMRI EVIDENCE"/"(fMRI)"; a caption "SIMPLIFIED ANATOMICAL MODEL". Gyri are procedural, said so.
- Study: 2020 / 355 PARTICIPANTS / RESEARCH STUDY, one dot per participant, the technique names spelled out, the
  result as two labelled columns (5.3 % BASELINE WEEK to 15.8 % PRACTICE WEEK, ≈3x) with the citation on screen
  (ASPY 2020 · FRONTIERS IN PSYCHOLOGY). Rejected: "unexplained cylinders" (columns without labels and hierarchy).
- Artistic licence is labelled as such in the notes (e.g. her eyes open in the dream: real lucid dreamers' eyes stay shut).

## 9. Editing rhythm

- One new visual development every 2.5-4 s; no hold over ~4 s without a change of framing, light or information.
- Cuts on word onsets or in the breath before a sentence; reveals on the reveal word; silence used once for emphasis.
- Opening: the subject (her, asleep) on screen at frame 0, the question's key word (होश, 3.40 s) carries the first
  visual event (eyes opening). Ending loops back to frame 0 (moon bloom), with the call to action (COMMENT) in amber.
