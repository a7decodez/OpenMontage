# v7 master revision: audit and checklist

Locked and checked:
- The narration MP3 is untouched (md5 53e42ad44b25a0c195fe369802b4bd64, 58.88 s).
- All 47 keywords keep their wording, order and onsets. `keyword_lock_check.py` against the pre-revision timeline gives IDENTICAL.

| Time (s) | Problem | Correction | Assets |
|---|---|---|---|
| 2.50–4.33 | Giant eye macro fills the frame | Natural close-up of her head on the pillow (65 mm, f/5.6); the eye opening stays synced to "hosh mein" (3.40) | act_wake k00–k05, re-rendered |
| 4.33–6.12 | Face too big in the push-in | Softer push-in (zoom 1.10 to 1.18, was 1.20 to 1.30) | bed_face |
| 8.12 | Stars transition ghosts the girl inside the brain | Kept short (0.4 s), no new figure | none |
| 11.17 | Push transition shows two faces | Hard match cut to the realise shot | timeline |
| 33.04 | Tube graphic lies across her sleeping face | Graphic wipe shortened to 0.45 s | timeline |
| 37.0–38.1 | Second giant eye | Same natural pillow close-up | bed_eye, re-rendered |
| 38.10 | Portal: oversized face in a white circle | Lid-bloom dissolve (she closes her eyes, the dream opens) | timeline |
| 41.73–45.96 | Repeats the 10.1 s hero shot (duplicate) | New three-quarter angle from above with the palm light | dream_hero2 bg/fg0/fg1 (new) |
| 45.96 | Spin swirl is unnatural | Dip to dark, back to the bedroom | timeline |
| 54.32 | Rack focus shows a blurred big head plus her full figure | Hard cut on the rise | timeline |
| All character shots | Flat, painted-looking clothes; strands too dark and scratchy | Draped jersey folds with weave variation; warmer strand tone. Every character plate re-rendered | all act_* keys, dream_*, bed_* plates |
| SFX | Transition sounds followed the old kinds | `sound.py` regenerated for the new kinds (−14 LUFS, narration untouched) | mix.wav |

Honest limits:
- The heroine is a free VRM anime model. Materials, folds, lighting and framing can improve, but she cannot become a photoreal human.
- Fine hair strands are CPU-bound. The eye close-ups use the sculpted hair without the strand layer, because the strands read as scratches at that size.
- A small 2.5D warp edge on the hair at about 51.8 s (the turn) may remain. It is checked in QC.
