# Cinematography for 9:16 science documentaries

Rules marked **[approved]** come from the Lucid Dreaming record (STYLE_BIBLE.md). The rest is the craft standard
this skill applies; adapt it to each topic and never reuse the same shot list twice.

## Hook (first 3 seconds)
- The subject is on screen at frame 0 (no logo, no title card) **[approved]**. The first visual event lands on the
  question's key word (Lucid Dreaming: her eyes part on होश, 3.40 s).
- Curiosity, not a false claim: show the phenomenon in its own setting, close, lit with intent.
- Before a revelation, build anticipation: a slow push, a held breath of silence, a riser that ends on the word.

## Shot vocabulary (when each earns its place)

| Shot | Use it to | Blender setup (Cycles) |
|---|---|---|
| Extreme close-up / macro | reveal texture or a small mechanism (a cell, an eye, a gear) | 85-100 mm, f/4-8 so the subject is sharp; one key light raking across the surface |
| Natural close-up | emotion, a person's reaction **[approved: 65 mm f/5.6]** | eyes on the upper third, no frame-filling features |
| Dolly in | a question, rising attention | 2.5D push 1.00 to 1.12-1.18 over the shot **[approved]**, eased |
| Dolly out / reveal | scale, context, "this is bigger than you think" | start inside the detail, end on the system |
| Tracking | follow a moving subject or a particle stream | camera parented to an empty on a curve, slight lag |
| Crane | transitions between worlds, an ending | **[approved]** lake up to the moon at the end |
| Orbit | explain a 3D structure (brain, molecule, planet) | **[approved]** true 3D orbit of the brain while lobes divide |
| Rack focus | compare two things in one frame | **[approved]** baseline column to practice column on the spoken number |
| Top-down / data view | turn people or objects into data | **[approved]** crowd to top-down, one dot per participant |
| Locked-off with internal motion | let a process play (fluid, growth) | only when the subject moves a lot; still add a faint drift |

## Movement rules
- Every shot moves, if only a slow drift **[approved]**; a beat "punch" (small zoom) only on a spoken number.
- One idea per move. A move starts on a word or a breath and settles before the next idea.
- No warp: 2.5D moves on depth plates are gentle (large moves tear edges and faces). If a move must be large,
  render the camera move in Blender instead.
- Keep faces and hands inside the safe area and away from the edge haze of the dream look **[approved, 53 s fix]**.

## Lighting
- Motivated sources: moonlight through a window, a lamp, the glow of the subject itself (amber = awareness).
- Key, fill and rim balanced so skin keeps its shape: rim at reduced power when the face turns to camera **[approved]**.
- Light-linking for object keys (the clock key lights the clock only) so faces are not blown out **[approved]**.
- Volumetrics sparingly (a world-volume density of 0.002-0.01 for depth); prefer a compositor haze over heavy volumes on CPU.

## Composition (9:16)
- Safe area: 80 px sides, top 180 px and bottom 300 px clear **[approved]**. Keywords in the upper third or the
  lower-middle band, never over a face.
- Subject on a third, eyes on the upper third, leading lines toward the keyword.
- Depth in three layers: foreground (out of focus), subject, background fragments.

## Materials (photoreal PBR)
- Skin: subsurface ~0.2, roughness 0.45-0.55 with fine variation; never uniform (waxy).
- Hair: Principled Hair BSDF, melanin ~0.74, redness ~0.42, strand-to-strand tone; strands off for macro shots.
- Cloth: weave or twill bump at fine scale + low-frequency drape folds; colour varied 0.9-1.06 **[approved v7]**.
- Hard surfaces: Poly Haven (CC0) textures; edge wear and roughness breakup; glass with thickness, not alpha.
- Procedural first (Geometry Nodes / Shader Nodes) when the topic needs scale or variation (forests, crowds, cells).

## Render budget (CPU, 4 cores)
- Plates 1440 px wide, 16-20 samples, denoise with albedo + normal; one test frame at 640 px / 8 samples first.
- Acting with key poses every 0.1-0.4 s blended by optical flow; add in-between keys where limbs sweep fast.
- Typical cost: a static plate 2-6 min, an acting key 3-4.5 min, the 60 s edit ~25 min (three 20 s chunks).
