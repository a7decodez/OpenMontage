# Test report: a7decodez-cinematic-3d

## Repair round (2026-12-16, after the first build)

All tests below ran on this machine. Nothing was rendered for a new video. The approved Lucid Dreaming files were only
read (narration md5 `53e42ad4…`, final master md5 `526a8865…`, both unchanged), and every test output went to the session
scratchpad. A backup of the skill and the Lucid scripts was made first (`/home/user/backups/pre_repair_20261216.tgz`).

### R1. Hindi transcription
The same Lucid narration was run through faster-whisper medium (int8, CPU) under six configurations. Each was scored
against the 196 word onsets measured during production (exact-text match within 0.5 s):

| Configuration | Words returned | Matched | Median onset error |
|---|---|---|---|
| whole file, VAD on, no conditioning (old skill default) | 137 | 110 / 196 | 43 ms |
| whole file, conditioning on (faster-whisper default) | 64 | 55 / 196 | 42 ms |
| whole file, VAD off, no conditioning | 137 | 110 / 196 | 43 ms |
| whole file, VAD on, conditioning on | 64 | 55 / 196 | 42 ms |
| **pause-chunked (12 chunks), no conditioning** | **194** | **151 / 196** | **43 ms** |
| whole file with the script as prompt | 188 | 151 / 196 | 42 ms |

Findings:
- **The cause was whole-file decoding, not VAD.** Whole-file decoding skipped phrases between 8 and 33 s whatever the settings.
- **Chunked decoding is now the default.** On the full run, `narration_analysis.py` returned 194 words, `uncovered_speech` was empty (nothing missing in 10.98 to 32.83 s), and the md5 was unchanged.
- **The remaining unmatched words are spelling variants,** such as Lucid in Devanagari versus Latin script. They are not missing words.
- **The script prompt is available as `--script`.** It only biases spelling and is never inserted as text.

Fixed bug: a word starting exactly on a pause edge was put in the previous sentence (floating-point rounding). The new subtitle check caught it, and it now has a 20 ms tolerance.

### R2. Keyword timing (locked list is authoritative)
`keyword_timing.py` merges the timings with the locked list first, then manual overrides, then Whisper suggestions:

| Test | Result |
|---|---|
| Lucid `KEYWORDS_LOCKED.txt` with the Lucid keyword map | 47 locked keywords reproduced exactly (assertion in code); exit 0 |
| Listen-checks (locked onset vs Whisper > 120 ms) | 5 flagged, nothing changed: ASLEEP +168 ms, SCIENCE +137, 2020 −266, 355 −212, LUCID DREAMS +390. The locked onsets were measured from the audio envelope and approved, so they stand |
| Override on a locked keyword (BRAIN 5.95) | refused, "CONFLICT", exit 1 |
| New-video plan (one override, one Whisper-only, one unknown word) | OVERRIDE / NEEDS_REVIEW / NOT_FOUND, exit 1 (not final) |

### R3. Dependencies and OpenMontage
- `pip install "websockets>=14.0"` installed websockets 17.4.
- The full registry `discover()` now loads: **164 tools registered, 39 available** locally (the rest need paid keys, a GPU or an unset provider).
- `video_stitch`: cut and crossfade (0.5 s) of two 4 s 1080×1920 clips → 8.02 s and 7.53 s, 30 fps, with audio. **PASS**.
- `blender_world` doctor: Blender 4.2.9 LTS found. **PASS**. Full world builds were not run.

### R4. Blender compatibility
`references/BLENDER_COMPATIBILITY.md` covers every integration. Blender stays at 4.2.9: nothing needed for production requires 5.x. Only video-to-blender's nodekit and the blender-agent-studio plugin (tested on 5.2) need 5.x.

### R5. CPU rendering (sample render)
The approved "crowd" plate was rendered at the approved scene settings (112 samples, 1296×2304, adaptive 0.02, OIDN ACCURATE) on 4 cores, alternating baseline and optimised runs:

| Run | Time | Image |
|---|---|---|
| baseline 1 (CPU shared with other jobs) | 402 s | reference |
| `cycles_cpu.py` (threads AUTO, persistent data, single tile) | 362 s | **bit-identical** to baseline |
| baseline 2 (CPU idle) | 355 s | bit-identical to baseline 1 |

Findings:
- The quality-neutral settings change nothing in the image and **do not measurably speed up a still** (362 vs 355 s is noise).
- Scene build and BVH take about 4 s; denoise and save take seconds. **Sampling is essentially all the cost.** The only real speed-ups are fewer samples or a higher adaptive threshold, which change the look and need the owner's approval.
- `render_estimate.py` prints per-job and total finish times in IST from the plate history. History must carry a settings tag: the approved crowd plate took 148 s at **32** samples, not 112.
- The approved `crowd.png` (32 samples, 14 Dec) differs from a 112-sample re-render with today's scene library. **Approved plates are the source of truth** and are never re-rendered without approval.

### R6. SFX catalogue
- **Catalogue size:** 467 → **492** sounds. 25 CC0 beds come from the deterministic generator `sfx_synth.py`; a rebuild gives byte-identical files. 2 duplicates (same SHA-1) are hidden.
- **Environmental ambience:** 3 → 28. New categories were added:

  | Category | Sounds |
  |---|---|
  | room_tone | 5 |
  | weather | 9 |
  | nature | 7 |
  | city_urban | 5 |
  | underwater | 3 (still under the 5-sound threshold) |
  | cinematic_atmosphere | 14 |
- **Bed checks:** every bed was checked for level (−30 LUFS static gain), peak, stereo and loop seam.
  - The first version used ffmpeg loudnorm, whose dynamic fallback broke 8 loop seams. It was replaced with a measured static gain (generator v2), after which all seams are clean.
  - `city-distant` sits at −37 LUFS (peak-limited).
  - `underwater-deep` and `tension-drone` were flagged for content (random bubbles, the waveform's natural step), not defects.
- **Category search:** a commercial-only search in all 16 categories returns relevant sounds.
- **A7-Sfx-kit- integration:**
  - an empty repo is reported
  - audio without a manifest is indexed as UNVERIFIED and never offered for commercial use
  - a `sounds.json` with a licence per entry is indexed normally
- **Wikimedia Commons CC0 fetch:** the fetcher was built and its licence gate tested. A dry run accepted "Howling wind.ogg" as CC0 and skipped the rest. **Bulk download failed:** Commons answered `429` and "cirrussearch-too-busy-error" to this container's shared address, even at one request per 30 s. No Commons audio was added.

### R7. Quality control
`render_qc.py` now has 18 checks. On the approved final, with the Lucid keyword timing, the draft captions, 21 assets and 17 real SFX cues: **all 18 PASS**.

Negative tests (each fault fails its check):

| Fault | Failed checks |
|---|---|
| +12 dB | loudness, clipping |
| 720×1280 at 25 fps | resolution, fps, frames, duration |
| file cut at 50 s | frames, duration, missing_frames |
| overlapping, short or late subtitles | subtitles |
| unresolved keyword | keyword_timing |
| missing and duplicate SFX | sfx |
| earlier test: 200 ms delay, moved keyword | narration_sync, keywords |

### R8. Pipeline stage gates
`pipeline_check.py` ran on a Lucid-shaped test project. The test project links to the originals and lives in the scratchpad.

| Stage | Result |
|---|---|
| narration lock | PASS |
| transcript coverage | PASS |
| shot breakdown (18 shots, no gap) | PASS |
| assets & licences | PASS |
| Blender plates | PASS |
| SFX & ambience | PASS |
| keyword timing | WARN (5 listen-checks) |
| subtitles | PASS (none) |
| assembly | PASS |
| final QC | PASS |

Result: **COMPLETE**. Any FAIL stops the run and reports NOT COMPLETE.

### R9. Structure
- The original validator, unchanged from the backup, run on the repaired skill: **70/70 PASS**. It was 64 checks before; the new files add 6 compile and link checks.
- The extended validator: **82/82 PASS**.

### R10. Not done or still limited
- No real CC0 field recordings (Commons throttled here).
- `underwater` has only 3 sounds.
- No measurable CPU speed-up without changing approved quality settings.
- OpenMontage `blender_world` builds were not run on 4.2.
- The A7 library audio is outside git (it can be regenerated).
- Not installed: BlenderProc, Sverchok, Natron, mcp-for-blender and the blender-agent-studio plugin.

---

## Initial build tests (before the repair)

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

## 4. Audio-driven editing (the narration is the master): initial build, superseded by R1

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

## 6. SFX selection: initial build, superseded by R6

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
