---
name: external-toolkits
description: Use Ara 3D Gen (realistic 3D characters, 261 animations, GLB/FBX export) and Agent Video Toolkit (Blender shot specs, qc.py render checks, commercial-licence SFX search) from OpenMontage. Use when a project needs 3D characters, character animation, Blender hero shots, a pre-upload QC report, or sound effects, and before installing or updating either repo.
---

# External toolkits (Ara 3D Gen + Agent Video Toolkit)

Full reference: `docs/integrations/external-toolkits.md`. Read it before first use in a session.
Role contract (always applies): `docs/integrations/production-role.md`. Never write or change the user's scripts or narration.

## Where they are

Beside OpenMontage, never inside it: `../3d-gen` (Ara 3D Gen) and `../agent-video-toolkit`.
Check they exist at the pinned commits before use:

```bash
bash scripts/setup_external_repos.sh --check   # from the OpenMontage folder's parent, or with a path
```

Missing? Run `bash OpenMontage/scripts/setup_external_repos.sh` (clone only) and tell the user.

## Hard rules

1. OpenMontage's pipeline still governs production (Rule Zero in `AGENT_GUIDE.md`). These are tools
   used inside its stages, not a second pipeline. Do not run the toolkit's `/video` flow.
2. The two repos are read-only pinned copies: never edit, commit or push in them. Build output
   (`node_modules/`, `.venv/`, `public/assets/`) is the only thing written there.
3. All outputs go to `OpenMontage/projects/<id>/` with an explicit path.
4. No paid services without the user's explicit approval: not fal.ai, ElevenLabs, Modal, RunPod,
   Meshy, Ideogram, 60db, or AI keys inside Ara. Free/local paths first.
5. Licences: follow the policy table in the reference doc. Never use Ara Studio music, Supertonic
   voices, FLUX klein 9B, TRELLIS stock export or any NC asset. Log every third-party asset in
   `projects/<id>/artifacts/asset_licences.md`.
6. Asset downloads (MakeHuman ~420 MB, Blender, sounds) are separate steps the user approves; they
   need network hosts listed in the reference doc.
7. Test on one short shot and show a comparison before batch work.

## Which tool for what

| Need | Use |
|---|---|
| Realistic human character, medical/science presets, mocap walk/sit/talk | Ara: export GLB/FBX (CLI or `ara3d` library) |
| Animate an existing rigged character (Mixamo, VRoid, Blender rig) | Ara import (`--model`); Biped/Rocketbox rigs: test first |
| Scene assembly in the same engine as Ara | OpenMontage `threejs_world` / Three.js scenes |
| Hero shot with Blender lighting | OpenMontage `blender_world`, or the toolkit's `tools/blender_render.py` shot spec |
| Check a render before upload | Toolkit `uv run tools/qc.py --render <copy.mp4>` (report only; `--fix` needs approval) |
| Sound effects | Toolkit `tools/sfx_search.py` (commercial CC only, writes `.attribution.txt`) |
