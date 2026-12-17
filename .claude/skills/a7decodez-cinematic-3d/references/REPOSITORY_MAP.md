# Repository map

Inspected on 2026-12-16 (README, LICENSE, install docs, examples, source layout, dependencies, bundled skills).
"Installed" means it runs on this machine now; "source only" means the code was read but nothing was installed.
Third-party code is referenced, never copied into this skill; each keeps its own licence and attribution.

Machine at inspection: Blender **4.2.9 LTS** (CPU, 4 cores), ffmpeg, Python 3.13 (numpy, scipy, OpenCV,
faster-whisper with the `medium` model cached), Node 22, Bun, uv. No GPU. No Natron. `websockets` 17.4 installed
in the 2026-12-16 repair, so OpenMontage's full tool registry loads. Blender version requirements per integration:
`BLENDER_COMPATIBILITY.md`.

## Owner repositories

| Repo | Licence | Capabilities | Production use | Status | How this skill uses it | Limits |
|---|---|---|---|---|---|---|
| [a7decodez/OpenMontage](https://github.com/a7decodez/OpenMontage) | AGPL-3.0 | Pipeline system: `pipeline_defs/*.yaml`, stage-director skills, 50+ tools (`tools/video/video_compose.py`, `video_stitch.py`, `tools/audio/audio_mixer.py`, `tools/analysis/*`), Backlot board, checkpoints | Primary assembly: project workspace, artifacts, scene plan, compose, publish | Cloned at `/home/user/OpenMontage`; Python tools import here | Follow `AGENT_GUIDE.md` Rule Zero: `cinematic` or `animation` pipeline, stage directors before each stage; projects under `OpenMontage/projects/<id>/` (gitignored) | Its generation tools default to paid providers: use only local/free tools. AGPL: keep modifications in the repo |
| [a7decodez/agent-video-toolkit](https://github.com/a7decodez/agent-video-toolkit) | MIT | Remotion templates, `tools/qc.py`, `copy_lint.py`, `sync_timing.py`, `docs/timing.md`, `docs/qc.md`, Blender (`tools/blender_render.py`), Manim | QC rules, loudness fix, copy lint for English on-screen text, timing method | Cloned at `/home/user/agent-video-toolkit`; `uv sync` needed for its tools | Run `uv run tools/copy_lint.py --text "..."` on new keywords; read `docs/timing.md`, `docs/qc.md`; `qc.py --render` for loudness | Remotion needs Node deps installed per template |
| [a7decodez/blender-agent-studio](https://github.com/a7decodez/blender-agent-studio) (fork of ifBars) | MIT | Claude Code plugin: bounded Blender MCP tools, 12 workflow skills (modeling, procedural, animation, character, rendering, simulation, asset validation, iterative refinement) | Modular Blender scene building with render-checked iterations | Source only (plugin not installed in this session; tested on Blender 5.2) | Read its skills (`plugins/blender-agent-studio/skills/*/SKILL.md`) for modelling, simulation and validation method; install the plugin on a machine with Blender 5.2 for its MCP tools | Blender 4.2 here: plugin untested on it |
| [a7decodez/3d-gen](https://github.com/a7decodez/3d-gen) (Ara 3D Gen) | MIT; base assets CC0 | Browser/CLI character builder (78 presets, 261 animations), export GLB/FBX/OBJ; Studio films; MCP server | Characters with CC0 base assets and mocap, as an alternative to the VRM heroine | Source + `node_modules` present; `npx ara3d export` CLI per its README | Export a rigged GLB, import in Blender, light and render in Cycles | Stylised realism; check a character's own asset licence |
| [a7decodez/sfx-kit](https://github.com/a7decodez/sfx-kit) (fork of wyzowl) | CC0 1.0 | 320 sounds in 28 categories, each with use/avoid notes, duration, **sync point**, loudness | Primary recorded SFX library | Cloned read-only at `/home/user/a7decodez/sfx-kit` | Indexed by `scripts/sfx_catalog.py` | Few ambiences, no lab/water beds (the A7 library's synthesised CC0 beds fill them) |
| [a7decodez/A7-Sfx-kit-](https://github.com/a7decodez/A7-Sfx-kit-) | none (empty) | **Empty on GitHub** (no commits) | — | Attached, empty | The catalogue indexes it automatically once it has a `sounds.json` (sfx-kit format); audio without one is listed as UNVERIFIED | Natural home for the A7 library (`sfx_synth.py` output + `sounds.json`) once the owner approves a push |

## New repositories

| Repo | Licence | Capabilities | Production use | Dependencies | Status | How this skill uses it | Limits |
|---|---|---|---|---|---|---|---|
| [gokayfem/video-to-blender](https://github.com/gokayfem/video-to-blender) | MIT | Skill `procedural-blender-nodes`: nodekit (build Geometry/Shader/compositor node graphs from Python, lint, read back as JSON), 39 tested NK node groups, validators | Procedural environments, motion as functions of time, compositor haze/glow graphs | Blender **5.2+**, Python 3 | Source only (temporary clone `/home/user/ext/video-to-blender`) | Use its method and rules (named sockets, framed groups, `validate.py`) when writing node graphs; run nodekit once Blender 5.2 is installed | Will not run on Blender 4.2.9 |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | GPL-3.0+ (MIT up to v2.3.4) | MCP server + Blender add-on: live scene inspection, object/material edits, Poly Haven / Sketchfab / Poly Pizza asset search, optional cloud render | Interactive scene work from a desktop with Blender open | `uv`, Blender add-on, a running Blender UI | Source only; not installed (needs a desktop Blender session) | Optional: on the owner's own computer, for live inspection. Batch production here stays headless | Executes arbitrary Python in Blender; cloud render and some asset sources are paid or CC-BY (attribution): keep free and CC0 |
| [DLR-RM/BlenderProc](https://github.com/DLR-RM/BlenderProc) | GPL-3.0 | Procedural photoreal pipeline: loaders (Haven, ShapeNet…), physics placement, PBR sampling, camera sampling, depth/normal/segmentation | Physically settled props (objects dropped onto tables), scattered realistic clutter, depth passes | `pip install blenderproc`; downloads Blender 4.2.1 unless pointed at an existing one | Source only; not installed | Optional for physics-settled set dressing; run with `--custom-blender-path` to the local 4.2.9 | Built for datasets; animation is manual |
| [nortikin/sverchok](https://github.com/nortikin/sverchok) | GPL-3.0 | Node-based parametric geometry add-on (hundreds of nodes) | Mathematical/scientific forms: fields, lattices, molecular-like structures, graphs | Blender add-on (bl_info min 3.5; README lists 4.5/5.1) | Source only; not installed; 4.2.9 compatibility untested | Optional for parametric science visuals; prefer native Geometry Nodes first | Large add-on; another dependency to keep in sync |
| [NatronGitHub/Natron](https://github.com/NatronGitHub/Natron) | GPL-2.0 | Node compositor (OpenFX), roto, tracking, colour | Multi-layer compositing, roto masks | Binary install (not in apt here) | Source only; not installed | Not needed by default: Blender's compositor and the NumPy/OpenCV finishing pass (approved look) cover glow, haze, masks, grades | Development is slow; adds a separate app |
| [sb-dev/video-production-skills](https://github.com/sb-dev/video-production-skills) | Apache-2.0 | Skills `video-production`, `video-evaluate`: artifact states (draft→selected→approved→locked, `approvedBy`), shot plans, continuity, picture lock, bounded retries | Approval discipline, continuity and evaluation checklists | Node; its default generation path is Replicate (paid) | Source only | Adopt the approval states and continuity checks (see QUALITY_CONTROL.md); do not use its paid generation path | — |
| [kmilo93sd/agent-video-editor](https://github.com/kmilo93sd/agent-video-editor) | MIT code; CC0 audio and graphics | Skill `editing-videos`: pacing per type, hooks, J/L cuts, audio levels, licensing; 113 CC0 SFX + 15 CC0 music | Edit rules, extra CC0 sounds and music beds | Node (search.mjs) | Source + library read (temporary shallow clone `/home/user/ext/agent-video-editor`; all 128 audio files present) | Library indexed by `sfx_catalog.py`; its Shorts pacing and audio-level rules inform SOUND_DESIGN.md | Re-clone to a stable path in each new session (the clone is ephemeral) |

## House skills already on this account (not duplicated here)

`a7decodez-3d` (software-rendered 3D Shorts), `a7cinema3d` (shot library prompts), `a7cinema2d`,
`a7-decodez-cinematic-short`, `narrated-science-short`. This skill is the **Blender/Cycles** route proven on Lucid
Dreaming; use `a7decodez-3d` when Blender is unavailable.

## Temporary clones

`/home/user/ext/*` are shallow inspection clones (depth 1, large blobs fetched on checkout) in an ephemeral container. Re-clone a
repository fully before production use. Nothing in them was executed.
