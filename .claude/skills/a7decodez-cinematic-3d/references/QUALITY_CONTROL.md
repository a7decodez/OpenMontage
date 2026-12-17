# Quality control

## Automatic (every preview and the final)
```bash
python3 scripts/pipeline_check.py <project> --expect-black 36.87,45.93      # 10 stage gates, render_qc last
# or the render checks alone:
python3 scripts/render_qc.py out/preview.mp4 source/narration.mp3 --lock analysis/narration_lock.json \
    --keywords-base KEYWORDS_LOCKED.tsv --keywords-now keywords_now.tsv --keyword-timing plan/keyword_timing.tsv \
    --assets plan/ASSET_MANIFEST.md --sfx plan/SFX_MANIFEST.md [--srt plan/captions.srt] \
    --expect-black 36.87,45.93 --report qc.json
```
| Check | Passes when |
|---|---|
| resolution, aspect, fps | 1080x1920, 9:16, 30/1 (or `--size`, `--fps`) |
| frames, duration | frame count = round((narration + `--tail`) × fps) ± 2; picture length within 2 frames |
| missing_frames | every frame timestamp steps exactly one frame |
| audio_duration | the audio covers the picture |
| narration_md5, narration_sync | md5 equals the lock; narration in the render at offset 0 (± 1 frame, correlation > 0.5) |
| loudness, clipping | −14 LUFS ± 0.5, true peak ≤ −1 dBTP; no run of 3+ full-scale samples |
| black, freeze, decode | black only where planned; no freeze > 0.8 s; decodes clean |
| keywords | the keyword sheet is identical to the locked one (text and onset) |
| keyword_timing | no NEEDS_REVIEW / NOT_FOUND keyword; every onset inside the video |
| subtitles (if any) | cues in order, no overlap, ≥ 0.5 s, inside the video, each starting within 0.30 s of speech |
| assets, sfx | every listed file exists; no identical SFX cue within 0.05 s; WARN when one file repeats too often |

A single FAIL makes OVERALL FAIL (exit 1) and `pipeline_check.py` reports NOT COMPLETE: the video is not done.
Tested on the approved Lucid Dreaming final (18 checks PASS) and on broken copies: 200 ms audio delay, a moved keyword,
+12 dB clipping, 720x1280 at 25 fps, a truncated file, overlapping or late subtitles, an unresolved keyword, a missing
and a duplicated SFX cue. Each fault failed its check (TEST_REPORT.md).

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
