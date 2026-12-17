# Sound design

## Libraries (searchable catalogue)
`scripts/sfx_catalog.py` indexes the libraries on the machine without copying audio:

```bash
python3 scripts/sfx_catalog.py build                 # rebuild references/sfx_catalogue.json + SFX_CATALOGUE.md
python3 scripts/sfx_catalog.py search "soft whoosh into dream" --cat transitions --max-dur 1.5 --commercial
python3 scripts/sfx_catalog.py gaps                  # categories with fewer than 5 usable sounds
```

| Library | Licence | Notes |
|---|---|---|
| a7decodez/sfx-kit | CC0 1.0 | 320 sounds with use/avoid notes and a measured **sync point** (`sync@`): put that point on the visual peak |
| agent-video-editor library | CC0 1.0 | 113 SFX + 15 music beds; includes three 30-45 s ambience beds |
| OpenMontage hyperframes sfx | Pixabay Content Licence | 19 sounds (whoosh-cinematic, riser, impact-bass, sparkle…): commercial use without credit; do not resell raw files |
| A7-Sfx-kit | owner | Empty on GitHub when this skill was built; indexed automatically once it has a sounds.json. Audio added without one is indexed as UNVERIFIED and never offered by `--commercial` |
| A7 library (`$A7_LIBRARY`, default `/home/user/a7-sfx-library`) | CC0 1.0 (own work) | 25 seamless 30 s ambience beds made by `scripts/sfx_synth.py` (room tone, lab, server room, wind, rain, ocean, stream, dawn birds, night forest, fire, city, underwater, sonar, tension drone, space, heartbeat, neural shimmer), −30 LUFS, static gain. Deterministic: the same command rebuilds identical files, so only the generator needs keeping. `scripts/sfx_fetch_commons.py` adds Wikimedia Commons recordings whose per-file licence metadata says CC0 (author, page URL and SHA-1 recorded) |

A7 categories: cinematic_impacts, whooshes, risers, mechanical, industrial_ambience, lab_science, water_liquid,
particles, environment_ambience, transitions, plus (since the repair) room_tone, weather, nature, city_urban, underwater,
cinematic_atmosphere. With the A7 library, environment_ambience went from 3 to 28 usable sounds; `underwater` (3) is still
under the gap threshold of 5. Beds are synthetic: good under narration, but not a substitute for a real field recording
in a quiet, exposed moment. Add real CC0 recordings with `sfx_fetch_commons.py` from a network Commons does not
throttle (this container's searches were refused as "too busy" on 2026-12-16).

## Selection logic (per event)
1. List visual events from the shot list: transitions, reveals, impacts, object actions, data appearing.
2. For each, search by the action and the mood ("glass column fills", "data points land", "dream opens").
3. Prefer: a sound whose `use_for` matches and whose `avoid_for` does not; a measured sync point; the shortest sound
   that covers the action; `--commercial` licences only.
4. Place the sound's sync point on the event frame. Never on top of a keyword's spoken word if it masks it.
5. Record every chosen sound in `SFX_MANIFEST.md` (id, file, licence, time, gain, reason).

## Music
- Approved: a synthesised, dark, suspenseful score that follows the story (drones, a heartbeat under data, risers
  into reveals, a silence for emphasis) **[approved]**. CC0 beds from agent-video-editor are an alternative.
- Emotional arc: curiosity (sparse) → wonder (wider) → evidence (pulse) → method (warm) → invitation (lift).
- Ducking: the bed about 21 dB under the voice in the speech band; no window closer than 8 dB **[approved]**.

## Mix and master
- The narration is mixed untouched (gain only); the final master is -14.0 LUFS integrated, true peak -1.0 dBTP.
- Check masking per 0.5 s window in the 300 Hz-4 kHz band against the narration.
- `scripts/render_qc.py` verifies loudness and that the narration in the render sits at offset 0.

## Licences
Before a commercial release, run `search --commercial` and copy each sound's licence into `SFX_MANIFEST.md`.
CC-BY sources (some Poly Pizza / Freesound items) need on-screen or description credit: avoid unless the owner agrees.
