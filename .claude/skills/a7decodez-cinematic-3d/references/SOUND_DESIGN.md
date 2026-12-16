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
| A7-Sfx-kit | owner | Empty on GitHub when this skill was built; indexed automatically once it has a sounds.json |

A7 categories: cinematic_impacts, whooshes, risers, mechanical, industrial_ambience, lab_science, water_liquid,
particles, environment_ambience, transitions. At build time `environment_ambience` was the only gap (3 usable
files): synthesise ambience beds (filtered noise, room tone, wind) in the project's `sound.py`, as Lucid Dreaming did.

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
