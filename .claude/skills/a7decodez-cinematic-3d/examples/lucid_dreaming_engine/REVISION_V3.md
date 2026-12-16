# Revision v3: scene audit and changes (review preview `film/out/review_preview_full_v3.mp4`)

Narration MP3 untouched. Every new beat sits on a measured word onset (analysis/word_onsets_measured.tsv).

## Audit of v2 (what was weak)

| Time | Shot (v2) | Problem |
|------|-----------|---------|
| 6.1–8.1 | Brain still (Cycles plate) | A still image with a zoom; glowing "glass" look, decorative rather than explanatory |
| 15.0–18.3 | Same brain still again | The same angle a second time; the PFC was a tint on a still |
| 18.3–26.4 | Crowd, one 8 s shot | The longest hold in the film; "355" was a number, the people were wallpaper |
| 26.4–33.0 | Lab cylinders | Labels drifted near the frame edge; no camera idea |
| 38.1–46.0 | Clock, one 7.9 s shot | A static medium shot for two full sentences |
| 46.0–50.6 | Dark bedroom | Nothing happened while the narration said "every night" |
| 50.6–58.9 | Back of her, one 8.3 s shot | The ending sat on one framing for 8 s |

## v3 changes

| Time | New | Purpose |
|------|-----|---------|
| 6.12–8.12 | **True 3D brain** (new renderer, `film/brain3d.py`, from the same anatomical mesh): the x-ray glass brain from her head resolves into anatomy as the camera pulls back and orbits; a scan plane passes through it on each beat of "ट्रेन भी किया जा सकता है" | Continuity from the x-ray, real parallax, an imaging metaphor instead of invented "signals" |
| 15.02–18.32 | **Progressive anatomy, true 3D orbit:** lateral view, then the lobes divide along the central and lateral sulci (15.50), the frontal lobe remains (16.10, labelled), the camera orbits to the front three-quarter, then the prefrontal cortex lights on both hemispheres (16.66, labelled, PRELIMINARY fMRI EVIDENCE) | It explains where the PFC is, step by step, before saying what it does |
| 18.32–22.55 | Crowd (2020 / 355 / PARTICIPANTS), then a cyan point lands on each of the 355 heads, front row to back (21.90) | People become data |
| 22.55–26.36 | **New top-down plate:** the points fly with the camera from the low angle to straight down (datafly transition); "EACH DOT = ONE PARTICIPANT"; MILD / SSILD; a scan ring passes over the dataset on "परीक्षण" with TECHNIQUES TESTED IN COMBINATION | Splits the 8 s hold; shows the dataset the result comes from |
| 26.36–33.04 | Lab: **rack focus** from the baseline column to the practice column as it rises on "15"; labels held in the safe area | The camera does the comparison |
| 38.10–41.73 | Clock: the amber ring moves to "पहचानना" (39.40) | Recognition on the word |
| 41.73–45.96 | **Callback:** a light flare out of the clock into the lucid moment; her eyes open on "पहचानने" (43.86), with a quiet return of the lucid harp | Ties the technique to the opening's definition of lucidity |
| 45.96–50.62 | **Nights passing:** window moonlight crosses the bed five times, faster each time, under "हर रात" | Visualises "not every night" |
| 50.62–54.32 | Back shot through the window | — |
| 54.32–58.88 | **New ending:** rack-focus cut to the lake, and the opening's crane in reverse up to the moon, which blooms into frame 0 | A visual callback that loops the Short |

## Sound

New layers in `sound.py` (`v3_layer`): the x-ray resolving, the scan per beat, the lobes dividing, the orbit, 355 soft data ticks as the points land, the camera rising to top-down, the scan ring, the rack focus, the flare, the harp callback, nights passing, and the crane riser. Narration clearance was rechecked: the bed's median is 21 dB under the voice in the speech band.

The A7 SFX kit repository is empty on GitHub (no commits), so the recorded sounds are still the CC0 and owner sounds from the other repositories, plus synthesis.

## Science notes for the new visuals

- Lobes: the boundaries are the central sulcus (frontal/parietal) and the lateral sulcus (temporal), with the occipital lobe at the back (simplified; the real parieto-occipital boundary is mostly on the medial face).
- The PFC is the frontal lobe ahead of the motor and premotor strips, lit on both hemispheres.
- The scan plane is an imaging metaphor, labelled SIMPLIFIED ANATOMICAL MODEL. It shows no mechanism.
- Gyri are procedural (a realistic pattern, not a specific person's anatomy).

## v4 (review preview `out/review_preview_full_v4.mp4`)

- Hair: real strand hair (Geometry Nodes curves, Principled Hair BSDF) over soft-alpha cards; the jagged card outline is gone.
- Acting: four shots now play rendered key poses blended along optical flow (act_realise, act_check, act_turn, act_fly in
  `plates_v3/`). Faces use small expression values only (no wide stare); the rise has extra poses so the blend never doubles her.
- Camera: a slow time-based drift under every move, so no shot is static; stronger pushes on B03b, B05, B05b, B06, B08, B11.
- Sound: a swish on the clock raise (38.2), the turn (50.9), air under the rise (56.55) with a high chime (57.3).
  Masking: no window closer than 8 dB to the voice. -14.0 LUFS, peak -0.9 dBFS, 1766 frames, narration md5 unchanged.

## v6: character-only replacement (new heroine)

Only the heroine changes. Narration, script, durations, camera moves, transitions, science, labels, graphics, keywords,
SFX, music, environments and the edit are untouched (timeline.py and sound.py have no v6 edits).

- Model: VRM 1.0 sample "VRM1_Constraint_Twist_Sample" (c) 2022 pixiv Inc., VRM Public License 1.0 (commercial use
  and modification allowed, no credit required). Copy and license note in blender/assets/character/anime/.
- lib_scene.py (backup film/_v3/lib_scene_v5style.py): HEROINE=anime by default; adapt_vrm joins body, face and hair,
  renames bones to the old rig's names, re-aims every bone along its limb with the old rig's roll (the importer had
  them all pointing up, so arms stayed in the T-pose), binds the tee and shorts to the body's weights (the sleeves
  hung on spring bones and stood out like wings), maps the face expressions (blink, smile, brows, jaw) to the VRM keys.
- Materials: physical Cycles shading over her painted textures: warm subsurface skin, hair with strand-to-strand tone,
  wet corneas with irises that keep their colour, knit cloth. No toon outlines.
- s2_character_b03.py (backup film/_v3/s2_character_b03_v5pre_anime.py): in B08 the clock sits lower and to her
  right, as her arm is shorter; otherwise it hid her face.
- Old character plates moved to film/_v3/plates_v3_hair2; every shot with her is re-rendered (master_v6.sh), so the
  old and new models are never mixed.
- Design sheet: film/out/heroine_design_v6.jpg. Review preview: film/out/review_preview_full_v6.mp4.

## v6b: refined heroine, eye opening at 4 s, checks

- Hands: hand and finger bones take the old rig's roll, so wrists and fingers bend as the poses were written.
- Hair: real strands (90k) over darker cards with shadow between layers; side hair laid behind the arms; irises 10%
  smaller and darker; faint skin mottling.
- Bed: duvet edge follows her neck; the lower arm tucked under the pillow (the hand had shown through the mattress).
- B08 clock below her chin; B10 turn wider (she meets our eyes) with both arms at rest.
- V02 (3.72-4.30): her eye opens on "आ सकते हो?" (act_wake, dissolved between keys; artistic, real lucid dreamers'
  eyes stay shut). V03: eyes open, the pillow-side eye half open; the x-ray brain sits in her cranium.
- B11 rise: five in-between poses (56.62-57.11), no ghost arms.
- QC: 1766 frames, 58.87 s, -14.0 LUFS, peak -0.9 dBFS, narration md5 unchanged, black only 36.87-37.13 (intended).
- Preview: film/out/review_preview_full_v6b.mp4; contact sheet film/out/review_contact_sheet_v6b.jpg.

## v6c-v6e (character polish, sharpness, final checks)
- Sharper face and eyes: 1440 px plates (framing kept with `kfix`), Cycles pixel filter 1.0, denoiser with albedo and
  normal passes, a light unsharp pass, dream glow 0.18 (was 0.40), the clock shot focused on her eye at f/3.2, the
  glow shot at f/2.8.
- Hair: strands only on the scalp (no braid clumps), a softer sheen (no white crown).
- Skin: warmer, with subsurface 0.20 and fine mottling, so the face holds its shape in the blue dream light.
- 11.2 s: the face-locked push measured again on the 1440 plates (it showed two faces).
- 38-41 s: her gaze set on the clock (her irises had slid under her lids).
- 56.5-57.3 s: 8 more keys through the arm sweep (ghost arms) and her irises kept in view as she looks up.
- Checks: 1766 frames, 58.87 s, -14.0 LUFS, peak -0.9 dBFS, narration md5 unchanged, black only at 36.87-37.13
  (intended), no freezes.
- v6f: the turn's rim light at 0.45 (turned toward the camera, it lit her face white and her irises colourless);
  the default gaze -6,-4 (was -14,-9) for the "Lucid" reveal, so her irises stay in view as she looks at her palm.
- v6g: the opening eye shot (2.5-4.33 s) and its return (37-38 s) reframed: 85 mm at f/8 (was a 100 mm macro at f/4),
  a soft pool of moonlight, sculpted hair without the strand layer, dream grade and motes, a gentler push. The lab
  column: mask, meniscus and labels measured on the plates (the rise showed a step and ghost liquid); the swing between
  the cylinders over 1.0 s (was 0.52 s). The 3D brain: a camera value left out of a key eases to its default (it
  snapped, a jump at 6.83 and 16.13 s).
- v6h: the eye opening retimed to the words (lids part on होश 3.40, open on आ सकते 3.80-4.18, held on हो?); keys reused.

## v7 (master revision)
- Every character plate re-rendered with draped jersey folds and a warmer hair tone.
- The giant eye shots (2.5 s, 37 s) are now a natural pillow close-up (65 mm, f/5.6); the eye opening still lands on "hosh mein".
- New three-quarter dream shot at 41.7 s (dream_hero2), so the 10.1 s shot is no longer repeated.
- Transitions: 11.17 and 54.32 hard cuts, 38.1 lid-bloom, 45.96 dip to dark, 33.04 graphic 0.45 s, softer push at 4.33.
- Sound regenerated for the new transitions.
- QC: 1766 frames, 58.867 s, −14.0 LUFS, peak −1.0 dBFS, narration md5 unchanged, keywords IDENTICAL. Black only at 36.87 (lamp) and 45.93 (dip).
- v7b: the 50.6–54.3 s camera move keeps her face near the centre (less push-in, pan right), so the dream edge haze no longer washes and warps it. Only c3 rebuilt; QC passed (1766 frames, −14.0 LUFS, narration md5 unchanged, keywords IDENTICAL).
- v7c: the clock rests in her palm (it hovered beside it); her long hair hangs with gravity in the clock shot and the 41.7 s shot (no stiff flared sheet); the 41.7 s shot uses a 56 mm lens aimed to keep her whole hand in frame, with a smaller camera arc. c2 and c3 rebuilt; QC passed (1766 frames, −14.0 LUFS, narration md5 unchanged, keywords IDENTICAL).
- v7d: hair tips kept outside her shirt in the clock shot (the hanging hair leans slightly back). c2, c3 rebuilt; QC passed.
- FINAL (approved by the user on v7d): film/out/lucid_dreaming_final_9x16.mp4, 1080x1920 30 fps, H.264 CRF 16 (the approved frames, bit-identical picture) + AAC 320k; 1766 frames, 58.867 s, −14.0 LUFS, peak −1.0 dBFS, narration md5 unchanged, keywords IDENTICAL, decodes clean.
