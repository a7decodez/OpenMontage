# Quality control

## Automatic (every preview and the final)
```bash
python3 scripts/render_qc.py out/preview.mp4 source/narration.mp3 --lock analysis/narration_lock.json \
    --keywords-base KEYWORDS_LOCKED.tsv --keywords-now keywords_now.tsv --expect-black 36.87,45.93 --report qc.json
```
format (1080x1920, 30 fps, frames = round(duration x 30) ± 2) · narration md5 equals the lock · narration in the
render at offset 0 (± 1 frame) · -14 LUFS ± 0.5, true peak ≤ -1 dBTP · black only where planned · no freeze > 0.8 s
· decodes clean · keywords identical to the locked sheet (text and onset).
It was tested on the approved Lucid Dreaming final (all PASS) and on a broken copy (200 ms audio delay and one moved
keyword: both FAIL).

## Visual (look, do not assume)
- **Contact sheet:** one frame every ~2.5 s, plus each transition's last-A / midpoint / first-B frames.
- **Pop scan:** frame difference at 108x192 grey; flag d > 3 x median + 1.5; every flag must be an intended cut,
  punch or light event.
- **Faces and hands:** crop each character shot at 2x: irises visible and aimed, no doubled features, fingers whole
  and inside frame, no hair through clothes, no clipping, no warped edges from the 2.5D camera.
- **Continuity:** same costume, hair, props and light direction across shots; an object held in one shot is still
  held in the next; no character appears twice in one frame.
- **Text:** inside the safe area, never over a face, appears on (not before) its word, leaves before the next idea.
- **Grade:** no crushed blacks or clipped faces (check histograms of faces), glow and vignette moderate.
- **Science:** every label matches FACT_CHECK.md; simplified models labelled.

## Continuity checklist (from video-production-skills `video-evaluate`, adapted)
character identity · wardrobe · props in hand · screen direction · light direction and colour per world · time of
day · eyeline · scale of objects · motion continuity across cuts · sound continuity (ambience does not drop out).

## Approval states (from video-production-skills)
draft → selected (agent may) → **approved / locked (owner only, recorded with who and when)**. An artifact marked
approved without the owner's message is unapproved. Locked: narration, keyword sheet, picture after final approval.

## Before the owner sees a preview
render_qc PASS · contact sheet reviewed · every owner note from the last round checked at its timestamp · known
limits written in the message · no final export started.

## Safety of originals
Never write to the source narration, another project's files, or the skill's archived engine. Make backups before
edits. `render_qc.py` and `narration_analysis.py` only read the narration (md5 checked before and after).
