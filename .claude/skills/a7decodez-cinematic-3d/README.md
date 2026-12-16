# a7decodez-cinematic-3d

A Claude Code skill for A7Decodez cinematic 3D science documentaries: 9:16 Shorts that follow the owner's locked narration MP3, rendered in Blender Cycles, with English-only keywords, CC0 sound design and automatic QC.
The reference production is the approved **Lucid Dreaming** Short.

Start with `SKILL.md`. Details are in `references/`, the fill-in forms in `templates/`, the reference production in `examples/`, and the tools in `scripts/`.

## Install

- **Inside this repository:** Claude Code loads the skill from `.claude/skills/a7decodez-cinematic-3d/` when it is opened in OpenMontage.
- **Elsewhere:** copy the folder to `~/.claude/skills/`, or zip it and upload it as a skill on claude.ai.

Requirements for the scripts:

- Python 3.10+ with `numpy`
- `ffmpeg` and `ffprobe`
- `faster-whisper`, for narration analysis only
- Blender 4.2 LTS, for rendering

```bash
python3 scripts/validate_skill.py          # structure, paths, scripts, catalogue
python3 scripts/sfx_catalog.py build       # rebuild the catalogue on this machine
```

`references/sfx_catalogue.json` stores absolute paths from the machine it was built on. Run `build` again after cloning the sound libraries (see `references/REPOSITORY_MAP.md` for the paths and environment variables).

## Status of every repository and tool (tested 2026-12-16)

| Repository / tool | Class | Notes |
|---|---|---|
| Blender 4.2.9 LTS (Cycles) | **installed, tested** | rendered the approved film. **CPU only, no GPU**: renders are slow, so estimate time in IST before each batch |
| ffmpeg / ffprobe | **installed, tested** | export, loudness, QC |
| faster-whisper (medium) | **installed, tested** | narration analysis. **Hindi issue:** it found about 137 of 196 words in the Lucid narration and missed words between 10.98 and 32.83 s. Section timing comes from acoustic pauses and stays complete; keyword onsets must come from the locked keyword file, never Whisper alone |
| a7decodez/OpenMontage | **installed, partly tested** | `video_stitch`, `video_compose`, `audio_mixer`, `visual_qa`, `composition_validator` and `lib.checkpoint` import and load. **Missing dependency:** the full tool registry needs the `websockets` package (`pip install -r requirements.txt`) |
| a7decodez/sfx-kit | **source, tested** | 320 CC0 sounds indexed |
| kmilo93sd/agent-video-editor | **source, tested** | 128 CC0 sounds and music beds indexed; MIT code |
| a7decodez/agent-video-toolkit | **optional** | QC, loudness and copy-lint methods; needs `uv sync` |
| a7decodez/3d-gen | **optional, source only** | CC0 character export CLI; not run |
| a7decodez/blender-agent-studio | **optional, source only** | plugin tested upstream on Blender 5.x; not installed |
| a7decodez/A7-Sfx-kit- | **empty** | no commits on GitHub; indexed automatically once it has a `sounds.json` |
| gokayfem/video-to-blender | **optional, source only** | needs Blender 5.2+ |
| ahujasid/mcp-for-blender | **optional, source only** | needs a desktop Blender and an MCP client |
| DLR-RM/BlenderProc | **optional, source only** | not installed |
| nortikin/sverchok | **optional, source only** | Blender add-on; untested on 4.2.9 |
| NatronGitHub/Natron | **optional, source only** | no binary; Blender's compositor covers the need |
| sb-dev/video-production-skills | **method only** | its generation uses paid Replicate, which is excluded |

Licences and the reasons behind each class are in `references/REPOSITORY_MAP.md`. Sound licences are in `references/SOUND_DESIGN.md` and the catalogue. No third-party code or audio is copied into this folder. `examples/lucid_dreaming_engine/` holds only the owner's own production code.

## Known limitations

1. `websockets` is missing, so the OpenMontage full tool registry does not load.
2. Rendering is CPU only, so Cycles plates take hours for a full Short.
3. Hindi and Hinglish transcription misses words, so keyword timing uses the locked list and manual checks.
4. Environmental ambience is thin (3 sounds in the catalogue).
5. A7-Sfx-kit- is empty.

The test results are in `TEST_REPORT.md`.
