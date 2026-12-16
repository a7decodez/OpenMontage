---
name: a7decodez-cinematic-3d
description: A7Decodez cinematic 3D science documentary production in Blender Cycles, proven on the approved Lucid Dreaming Short. Makes 9:16 narrated documentaries from the owner's locked Hindi/Hinglish narration MP3, with English-only keywords, motivated transitions, CC0 sound design and full QC, assembled through OpenMontage. Use when the user invokes a7decodez-cinematic-3d or asks for a new A7Decodez cinematic 3D documentary; use a7decodez-3d instead when Blender is unavailable.
---

# A7Decodez cinematic 3D documentary

The owner's house workflow for premium 9:16 3D science documentaries. The approved reference is **Lucid Dreaming**
(final v7d). Its decisions, rejections and source code are in this skill.

## Non-negotiables (read first)
1. **Free only.** Local Blender, local Whisper, CC0 / Pixabay / owner sounds. Never use a paid API (fal.ai is
   connected but paid) unless the owner explicitly asks.
2. **The narration MP3 is the master and is LOCKED.** Read it only. Never edit, trim, stretch, regenerate or move
   it. Its md5 is checked at every build.
3. **On-screen text is English only, and keywords lock once approved:** same wording, order and onsets. No subtitles.
4. **Owner approval gates:** brief → shot list and keywords → look → full-length preview. **Never final-render
   without explicit approval.**
5. **Preserve everything.** Work in a new project folder. Back up before editing. Never write to the source, to
   another project, or to this skill's archive.
6. **Science honesty.** Never invent results, anatomy or numbers. Label visualisations as such.
7. **Usage is limited.** Test one frame before any batch. Give time estimates in IST.

## Read before you work
| When | Read |
|---|---|
| Always, first | `references/STYLE_BIBLE.md` (approved vs rejected decisions) |
| Planning stages and tools | `references/PRODUCTION_PIPELINE.md`, `references/REPOSITORY_MAP.md` |
| Shots, lenses, light, materials | `references/CINEMATOGRAPHY.md` |
| Joins between shots | `references/TRANSITIONS.md` |
| SFX and music | `references/SOUND_DESIGN.md` (+ `scripts/sfx_catalog.py`) |
| Any claim, number or diagram | `references/SCIENTIFIC_ACCURACY.md` |
| Before every preview and the final | `references/QUALITY_CONTROL.md`, `templates/RENDER_CHECKLIST.md` |
| What "approved" looked like | `examples/APPROVED_PRODUCTION_EXAMPLE.md`, `examples/lucid_dreaming_engine/` |
| Assembly | `OpenMontage/AGENT_GUIDE.md` (Rule Zero: pipeline, preflight, stage directors) |

## Workflow when invoked for a new documentary
1. **Intake.** Copy the narration read-only into a new project. Run
   `python3 scripts/narration_analysis.py source/narr.mp3 analysis/`. This gives the md5 lock, words with
   measured onsets, pauses, sentence spans and a scene-plan seed. Fill in words Whisper missed from the script.
2. **Subject.** List the visual requirements and every claim. Fact-check against primary sources (`FACT_CHECK.md`).
3. **Brief.** Fill in `templates/PROJECT_BRIEF.md`: the worlds, the grades from the bible, the hook at frame 0,
   the ending callback, and what is new versus the last film. ⛔ Owner approval.
4. **Storyboard and shot list** (`templates/SHOT_LIST.md`). One development every 2.5–4 s, every cut on a word,
   every transition motivated, keywords on their measured onsets. ⛔ Approval, then lock the keyword sheet.
5. **Tools and assets.** Pick tools per shot from REPOSITORY_MAP. Use licensed assets only and record them in
   `templates/ASSET_MANIFEST.md`.
6. **Look development.** Render one test frame per world, plus a character sheet. ⛔ Approval.
7. **Build.** Copy the engine from `examples/lucid_dreaming_engine/`. Render the Blender plates (modular scene
   scripts, `PLATE=1`), then the timeline and edit in 20 s chunks, one at a time.
8. **Sound.** Search with `python3 scripts/sfx_catalog.py search "<action>" --commercial`. Put each sound's sync point
   on its event, synthesise any beds that are missing, mix to −14 LUFS, and fill in `templates/SFX_MANIFEST.md`.
9. **Assembly** in the OpenMontage project workspace: concat and mux, checkpoints, artifacts.
10. **QC.** Run `python3 scripts/render_qc.py <render> <narration> --lock … --keywords-base … --keywords-now …`.
    Then build a contact sheet, run a pop scan, and check faces, hands and transition midpoints.
11. **Review.** Send the share copy and the contact sheet with honest limits. ⛔ Stop for approval.
12. **Final export** only after "approved". Reuse the approved frames, re-run QC and update the revision log.

Reuse the approved decisions, but adapt the look to each topic. Never repeat the same shot list or transitions.

## Tool choice in one line each
Characters: the engine's VRM pipeline or 3d-gen CC0 characters. Environments: Blender with Poly Haven CC0.
Procedural forms: Geometry Nodes (the video-to-blender method on Blender 5.2+) or Sverchok. Physics set-dressing:
BlenderProc. Compositing: the engine's finishing pass plus Blender's compositor (Natron is optional and not
installed). Edit rules: AGENT_GUIDE plus agent-video-editor. Approval states: video-production-skills. Without
Blender, use the `a7decodez-3d` skill.

## Validate this skill
`python3 scripts/validate_skill.py` checks the structure, links, scripts, repository paths and catalogue.
The latest run is in `TEST_REPORT.md`.
