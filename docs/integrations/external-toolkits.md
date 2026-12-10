# External toolkits: Ara 3D Gen and Agent Video Toolkit

OpenMontage stays the production pipeline. Two independent repositories sit **beside** it, each in
its own folder at a pinned commit, and are called by path. Their source is never copied into
OpenMontage, and OpenMontage's source is never copied into them.

```
<base>/                         (the folder that holds the OpenMontage checkout, /home/user in cloud sessions)
├── OpenMontage/                main pipeline, projects/, Backlot board, composition (Remotion / HyperFrames)
├── 3d-gen/                     Ara 3D Gen: realistic 3D characters + animations  (read-only, pinned)
└── agent-video-toolkit/        Agent Video Toolkit: Blender shots, QC, SFX search (read-only, pinned)
```

## Pinned versions

| Repository | Folder | Commit | Commit date | Licence |
|---|---|---|---|---|
| [olatunde85/3d-gen](https://github.com/olatunde85/3d-gen) (Ara 3D Gen) | `3d-gen/` | `e7e0c390756d71077b762e0156750aaad42e3612` | 2026-12-09 | MIT |
| [digitalsamba/agent-video-toolkit](https://github.com/digitalsamba/agent-video-toolkit) | `agent-video-toolkit/` | `ced15c00efb8e896ac4bc3be2cec56bb3d2d0e27` | 2026-12-08 | MIT |

The pins live in `scripts/setup_external_repos.sh`. To move a pin: review the upstream diff and
its licence files, change the commit there and in this table, and run `--check`.

## Setup

```bash
bash OpenMontage/scripts/setup_external_repos.sh              # clone + verify (no dependency install)
bash OpenMontage/scripts/setup_external_repos.sh --with-deps  # + npm ci (Ara) and uv sync (toolkit core)
bash OpenMontage/scripts/setup_external_repos.sh --check      # verify only; exit 1 if anything differs
```

The script never overwrites or deletes an existing folder, disables `git push` on the pinned
copies, and downloads no assets. These are separate, deliberate steps, each needing network access:

| Step | Command | Downloads | Network host |
|---|---|---|---|
| Ara character data (CC0) | `cd 3d-gen && npm run setup-assets` | ~420 MB MakeHuman data, builds ~50 MB | `files.makehumancommunity.org` (+ GitHub) |
| Blender 4.2 LTS (optional) | tarball from blender.org | ~350 MB | `download.blender.org` |
| Sound-effect search (optional) | `uv run tools/sfx_search.py` in the toolkit | per sound | `api.openverse.org`, `cdn.freesound.org` |

## Roles

| Repository | Role | Use it for | Hands over |
|---|---|---|---|
| OpenMontage | Orchestrator and project home | Pipelines, stage directors, `projects/<id>/`, Backlot, `threejs_world`, `blender_world`, `video_compose`, local STT/subtitles | Final render |
| Ara 3D Gen | Character factory | Realistic MakeHuman humans, 78 presets (Doctor, Nurse, Lab Scientist...), 261 animations incl. CMU mocap, face expressions + visemes, Mixamo-named rig; animates imported rigged FBX/GLB/VRM characters | GLB/FBX in `projects/<id>/assets/3d/characters/` |
| Agent Video Toolkit | Specialist toolbox | `qc.py` (loudness vs -14 LUFS, freezes, black frames, opening, layout), Blender shot specs (`tools/blender_render.py`), `sfx_search.py` (commercial CC only, writes credits), captions, 9:16 cut-downs | Reports, Blender clips, SFX + `.attribution.txt` in the project |

### Default 3D documentary flow

1. OpenMontage pipeline: script, scene plan, shot list (narration is the timing master).
2. Ara: export each character with the clips the shot needs, into the project:
   - Full CLI (animations, imported models, props): the npm package built from this repo, pinned by version:
     `npx ara3d@0.28.0 export --preset "The Doctor" --animations idle --formats glb,fbx --detail high --out OpenMontage/projects/<id>/assets/3d/characters`
     (`npx ara3d@0.28.0 animations` lists clip names; every flag is in `3d-gen/docs/cli.md`).
   - Pinned clone, basic export (preset/random/params, detail, formats, no clip selection):
     `cd 3d-gen && npm run export -- --preset "The Doctor" --formats glb --detail high --out ../OpenMontage/projects/<id>/assets/3d/characters`
   - Both need the CC0 character data first (see Setup): the clone builds it with `setup-assets`, the npm CLI downloads it on first use.
3. Scenes: Three.js by default (Ara's own engine, OpenMontage `threejs_world`, Rocketbox/Ara GLBs load directly);
   Blender for selected hero shots via `blender_world` or the toolkit's shot specs.
4. Compose in OpenMontage (`video_compose`, Remotion or HyperFrames, per the runtime rule in `AGENT_GUIDE.md`).
5. QC a **copy** of the render: `cd ../agent-video-toolkit && uv run tools/qc.py --render <copy.mp4>` (report only;
   `--fix` writes a new `.loudnorm.mp4` and must be approved first).

Rules: every output path is under `OpenMontage/projects/<id>/`; nothing is written inside `3d-gen/` or
`agent-video-toolkit/` except their own build output (`node_modules/`, `.venv/`, `public/assets/`).

## Commercial-use policy (YouTube monetisation)

| Allowed | Excluded, or ask the user first |
|---|---|
| Code of all three repos (MIT) | Ara Studio music (own rights, credits not in repo) |
| Ara MakeHuman bodies, skins, hair, clothes (CC0, no credit) | Ara Supertonic voices (OpenRAIL-M use restrictions) |
| Ara exported characters ("yours, commercially, no attribution") | Toolkit FLUX.2 klein 9B (non-commercial) |
| CMU mocap clips (commercial use OK; data not resold; credit is good practice) | TRELLIS stock export (evaluation only; RMBG-2.0 is CC BY-NC) |
| Blender (GPL) and everything rendered with it | Paid: ElevenLabs, Ideogram, 60db, Meshy, Modal, RunPod, Gemini/OpenAI/Claude keys in Ara |
| Rocketbox (MIT, keep notice); BodyParts3D (CC BY-SA 2.1 JP, credit) | Paid: fal.ai (configured in this environment: never call without asking) |
| Openverse/Freesound CC0 and CC BY (credit in description) | Anything CC BY-NC or "all rights reserved" |

Record every third-party asset, its licence and its credit line in `projects/<id>/artifacts/asset_licences.md`.

## Known limits

- Cloud sessions have no GPU (4 CPU cores): Three.js, QC and Ara exports are fine; Blender is for tests only.
- Ara's importer lists Mixamo, CMU, Unreal, Daz, VRoid and Blender bone names, not 3ds Max Biped (`Bip01`,
  used by Rocketbox). Test one Rocketbox character before relying on it; renaming bones to Mixamo in Blender is the fallback.
- The older `.claude/skills/video_toolkit` skill assumes `~/.openclaw/workspace/claude-code-video-toolkit` and
  Modal/RunPod GPUs. For this setup use the `external-toolkits` skill and the paths above instead.
