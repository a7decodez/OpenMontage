# Production pipeline

Stages with gates. ⛔ = stop and wait for the owner. Times are rough CPU estimates on 4 cores; say them in IST.

| # | Stage | Do | Tools | Output | Gate |
|---|---|---|---|---|---|
| 0 | Intake | Copy the narration read-only into the project; record its md5. Read the script. Ask only what cannot be inferred | `scripts/narration_analysis.py` | `narration_lock.json` | — |
| 1 | Audio analysis | Words, measured onsets, pauses, sentence spans, speech without words; never invent a missed word | `narration_analysis.py` (faster-whisper medium, local, pause-chunked) | `words.tsv`, `sentences.tsv`, `scene_plan_seed.tsv`, `uncovered_speech.tsv` | — |
| 2 | Subject analysis | What must be seen; the science claims and their evidence | web search for primary sources | `SCIENCE.md`, `FACT_CHECK.md` | — |
| 3 | Treatment | Worlds (reality / dream or subject / science), palette and grades from the bible, hook, ending callback | STYLE_BIBLE.md | `templates/PROJECT_BRIEF.md` filled | ⛔ brief approval |
| 4 | Storyboard and shot list | One development every 2.5-4 s, each shot on its words, transitions with motivations, keywords with onsets | CINEMATOGRAPHY.md, TRANSITIONS.md | `SHOT_LIST.md`, keyword sheet (text, onset) | ⛔ shot list + keyword approval (then LOCK the keywords) |
| 5 | Tool selection | Pick per shot: native Blender (default), Geometry Nodes, BlenderProc physics, Sverchok, 3d-gen character, software 3D | REPOSITORY_MAP.md | tool column in SHOT_LIST | — |
| 6 | Assets | Licensed assets only (CC0 first): Poly Haven, 3d-gen CC0 characters, VRM Public License models | `ASSET_MANIFEST.md` | assets in `blender/assets/` with licence notes | — |
| 7 | Look development | One test frame per world at 640 px / 8 samples; character design sheet | Blender | `lookdev/*.png` | ⛔ look approval |
| 8 | Plates | Modular scene scripts (one per world), `PLATE=1` writes PNG + depth + camera; acting as key poses | engine `blender_scripts/`, `render_plates.sh` | `film/plates/` | — |
| 9 | Edit build | Timeline (shots, keys, transitions, keyword sheet), 2.5D camera, grades, graphics; build in 20 s chunks sequentially | engine `film/build_film.py`, `timeline.py`, `graphics.py`, `motion.py` | `film/build/c*.mp4` | — |
| 10 | Sound | Score + SFX on visual events from the catalogue; duck under narration; -14 LUFS | `sfx_catalog.py`, engine `sound.py` | `mix.wav`, `SFX_MANIFEST.md` | — |
| 11 | Assembly | Concat chunks, mux with the mix; OpenMontage `video_stitch` / `audio_mixer` and its project workspace + checkpoints | OpenMontage | `review_preview_full_vN.mp4` | — |
| 12 | QC | Stage gates, then the full checklist | `pipeline_check.py` (runs `render_qc.py` last), QUALITY_CONTROL.md | `pipeline_report.json`, `qc_report.json`, contact sheet | NOT COMPLETE on any FAIL |
| 13 | Review | Send the share copy and the contact sheet; list known limits honestly | — | — | ⛔ owner approval of the full-length preview |
| 14 | Final export | Only after explicit approval; reuse the approved frames bit-for-bit when they are already master quality | ffmpeg | `final_9x16.mp4` | re-run `render_qc.py` |

## OpenMontage integration
- Follow `OpenMontage/AGENT_GUIDE.md`: Rule Zero (a pipeline, preflight, the stage director skill before each
  stage). Pipeline: `cinematic` (mood-led) or `animation`; record the decision in the decision log.
- Project workspace: `python -c "from lib.checkpoint import init_project; init_project('<id>', title='<Title>', pipeline_type='cinematic')"`
  under `OpenMontage/projects/<id>/` (gitignored). Write artifacts (`script`, `scene_plan`, `asset_manifest`,
  `edit_decisions`) there so the Backlot board shows them.
- The picture is rendered by this skill's engine (Blender plates + `build_film.py`); OpenMontage assembles,
  mixes, checkpoints and reviews. Use only local tools: its generation tools default to paid providers.
- Verified importable here: `tools.video.video_stitch`, `video_compose`, `tools.audio.audio_mixer`,
  `tools.analysis.visual_qa`, `composition_validator`, `lib.checkpoint`. The full registry loads since
  `websockets` 17.4 was installed in the repair (164 tools registered, 39 available locally; the rest need paid keys or
  a GPU). `video_stitch` cut and crossfade and the `blender_world` doctor (Blender 4.2.9) were tested.

## Tool selection
| Need | First choice | Alternatives |
|---|---|---|
| Characters | the approved VRM heroine pipeline (engine `lib_scene.py`) | 3d-gen CC0 characters (GLB) |
| Environments | Blender + Poly Haven CC0 | video-to-blender node method (Blender 5.2+), BlenderProc for physics-settled clutter |
| Scientific forms | Geometry Nodes | Sverchok (parametric), the engine's software 3D (`brain3d.py`) for exact geometry |
| Simulation | Blender fluid/cloth/particles (bake at low res first) | blender-agent-studio simulation workflow skill |
| Compositing | the engine's NumPy/OpenCV finishing + Blender compositor | Natron only for heavy roto/tracking (not installed) |
| Edit rules | AGENT_GUIDE + agent-video-editor pacing rules | video-production-skills approval states |
| No Blender | `a7decodez-3d` house skill (software renderer) | — |

## Working rules
- New project = copy the engine from `examples/lucid_dreaming_engine/` into the project; never edit the archive or
  another project's files. Back up a file to `_vN/` before changing it.
- Sequential builds when memory is tight (two parallel chunk builds plus Blender were killed once).
- The container can restart: run long chains with `setsid nohup`, make scripts resumable (skip existing files),
  and keep the session active with foreground checks of <= 10 minutes.
- Test one frame before every batch; look at it before rendering the rest.
