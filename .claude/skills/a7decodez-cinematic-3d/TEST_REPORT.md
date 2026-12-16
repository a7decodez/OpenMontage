# Test report: a7decodez-cinematic-3d

Date: 2026-12-16. Machine: the cloud container used for Lucid Dreaming (Blender 4.2.9 LTS, CPU only, ffmpeg, faster-whisper medium cached).
Nothing was rendered for a new video. No original file or repository was changed.

## 1. Structure and paths

`python3 scripts/validate_skill.py` checks the required files, the frontmatter, SKILL.md under 160 lines, that every backticked path inside the skill resolves, that all scripts compile, the repo paths (required and optional) and the SFX catalogue.

Result: **64 checks, 64 pass, 0 warn, 0 fail.**

## 2. Repository access

| Repo | Access | Result |
|---|---|---|
| OpenMontage, agent-video-toolkit, blender-agent-studio, 3d-gen | session clones | read; git status clean before and after |
| sfx-kit | read-only clone (add_repo returned read access) | read; clean |
| A7-Sfx-kit- | session clone | **empty repository** (no commits); reported, nothing to index |
| video-to-blender, mcp-for-blender, BlenderProc, video-production-skills, sverchok, agent-video-editor, Natron | temporary shallow clones in `/home/user/ext/` | read only; no code from them was executed |

## 3. Tool identification (installed vs available)

| Tool | Status | Proven by |
|---|---|---|
| Blender 4.2.9 LTS (Cycles CPU) | installed | rendered every Lucid Dreaming plate |
| ffmpeg / ffprobe | installed | master export and QC |
| faster-whisper (medium) | installed | `narration_analysis.py` run below |
| OpenMontage tools | installed as source with Python deps | `video_stitch`, `video_compose`, `audio_mixer`, `visual_qa`, `composition_validator`, `lib.checkpoint` import; the full registry needs `websockets` (missing) |
| agent-video-toolkit | source; templates need `npm install` per template | not run in this test |
| 3d-gen (`npx ara3d export`) | source with node_modules | not run |
| blender-agent-studio plugin | source only, not installed as a plugin; tested upstream on Blender 5.x | not run |
| video-to-blender | source only; needs Blender 5.2+ | not run |
| mcp-for-blender | source only; needs the Blender add-on plus an MCP client | not run |
| BlenderProc | source only; downloads its own Blender on first run | not run |
| Sverchok | source only; Blender add-on | not run |
| Natron | source only; no binary on this machine | not run; the Blender compositor and ffmpeg cover the same needs |
| video-production-skills | source only; its generation path uses paid Replicate | excluded by the free-only rule |
| agent-video-editor | source plus 128 CC0 audio files | audio indexed in the catalogue |

## 4. Audio-driven editing (the narration is the master)

`scripts/narration_analysis.py` on the approved Lucid Dreaming MP3:
- md5 `53e42ad44b25a0c195fe369802b4bd64` was the same before and after the run (`unchanged_by_analysis: true`)
- 58.88 s and 1767 frames at 30 fps; 13 spans cover 0 to 58.9 s with no gap
- span edges at 18.1, 26.16, 33.03, 41.79, 46.08, 50.63 and 57.55 s match the cuts of the approved edit
- run time about 40 s

**Known limit:** Whisper dropped words in the Hindi narration (137 found out of about 196). Sentence spans come from acoustic pauses, so the timeline stays complete, and the script warns that words are missing at 10.98 to 32.83 s. Word-level keyword onsets must come from the locked keyword file or a manual check, never from Whisper alone.

## 5. Render QC

`scripts/render_qc.py` on the approved final, `lucid_dreaming_final_9x16.mp4`:

| Check | Result |
|---|---|
| format | PASS (1080×1920, 30 fps, 1766 frames) |
| narration_md5 | PASS |
| narration_sync | PASS (offset +0 ms, correlation 0.80) |
| loudness | PASS (−14.0 LUFS, −1.0 dBTP) |
| black | PASS (only the expected dips at 36.87 and 45.93 s) |
| freeze | PASS |
| decode | PASS |
| keywords | PASS (47 IDENTICAL) |

**Negative test:** the same file with the narration delayed 200 ms on all channels, and one keyword moved from 5.923 to 5.99 s. Result: narration_sync **FAIL** (+200 ms), keywords **FAIL** (BRAIN moved). The checks catch both faults.

## 6. SFX selection

`scripts/sfx_catalog.py build` indexed 467 sounds (sfx-kit 320, agent-video-editor 128, OpenMontage 19, A7-Sfx-kit- 0). All are CC0 except OpenMontage's, which are Pixabay licence.

Category counts: impacts 72, whooshes 40, risers 66, mechanical 68, industrial 10, lab 52, water 15, particles 19, **environmental ambience 3 (gap)**, transitions 100.

These searches used `--commercial`, and each returned a sensible top match:

| Need | Top result |
|---|---|
| tiny creature drops into water | sfxkit:props-splash (0.67 s, sync at 0.013 s) |
| microscope scan beep | ave:beep-short |
| slow riser before a big reveal | ave:riser-medium-4s |
| deep hit on a title reveal | sfxkit:impact-deep-firm |
| particles shimmering in light | sfxkit:shimmer-long-bright |
| soft air transition | sfxkit:whoosh-medium-soft (sync at 0.229 s) |
| clock tick | sfxkit:time-clock |
| water drip | sfxkit:props-drip |

One mislabel remains: `shimmer-long-soft` is also tagged mechanical. It is harmless, because the scoring still ranks it under particles.

## 7. Sample-brief dry run (planning only, nothing rendered)

The test brief is hypothetical: a 45 s, 9:16 Hindi narration about how tardigrades survive drying out. No MP3 exists, so the timings below are placeholders that would be replaced by `narration_analysis.py` spans. Facts are marked **to verify**, and no numbers were invented.

| # | Narration beat (span) | Shot (CINEMATOGRAPHY) | Transition in (TRANSITIONS) | SFX (catalogue) | Keyword |
|---|---|---|---|---|---|
| 1 | hook: "this animal can survive almost anything" | macro push-in through moss droplets to the creature | cold open, no transition | props-drip, then impact-deep-firm on the reveal | TARDIGRADE |
| 2 | what it is | lit specimen turntable, 85 mm | soft whoosh match-dissolve | whoosh-medium-soft | MICRO-ANIMAL |
| 3 | drying out: tun state (**to verify**) | body curls into a tun; time-lapse light | morph cut on the shape | riser-medium-4s into a shimmer | TUN |
| 4 | protective proteins (**to verify** names and claims) | inside-cell diagram, English-only labels | light-leak dip | beep-short ×2 on the label builds | PROTECTION |
| 5 | rehydration and revival | water floods in, the creature unfurls | J-cut: the water is heard before the cut | props-splash at the cut's sync point | REVIVAL |
| 6 | close and loop | pull back to moss, matching shot 1 | dissolve to the first frame | whoosh-slow-soft | (none) |

Gates checked in the plan:
- the brief is approved before any render
- one test frame per shot before the plates
- a fact-check record for rows 3 and 4 (SCIENTIFIC_ACCURACY)
- the environmental ambience gap: the plan needs a moss and forest bed the catalogue lacks, so it is flagged for a free CC0 source or a synthesised bed instead of a paid one

**Outcome:** the templates (PROJECT_BRIEF, SHOT_LIST, SFX_MANIFEST) carried every field the plan needed, and no step needed a paid API.

## 8. No overwriting

After all the tests:
- the narration md5 is `53e42ad4…` (unchanged)
- the approved final md5 is `526a8865…` (unchanged)
- git status shows 0 changed files in OpenMontage, agent-video-toolkit, blender-agent-studio, 3d-gen, A7-Sfx-kit- and sfx-kit
- test outputs went only to the session scratchpad

## 9. What remains unavailable

- Natron, BlenderProc, Sverchok, mcp-for-blender, video-to-blender, and the blender-agent-studio plugin (Blender 5.x)
- the OpenMontage full registry, until `websockets` is installed
- no GPU, so Cycles renders are slow and need an IST time estimate before every batch
- A7-Sfx-kit- is empty
- environmental ambience is thin (3 sounds)
- Whisper misses words in Hindi
- the `/home/user/ext/` clones and this container are temporary: re-clone, and keep the skill by upload or commit
