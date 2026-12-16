# Transitions: every join is motivated

A transition must connect the end of one shot to the start of the next through **shape, motion, light, sound or
meaning**. Decoration alone is not a reason. Plan transitions in the shot list's `tin` column with the motivation.

## Decision order
1. **Hard cut** on a word onset or in the breath before a sentence. Default. Cleanest, never doubles a face **[approved]**.
2. **Match cut** (shape or motion): the round moon becomes a round eye, a falling drop becomes a falling planet.
   Align the matching element's screen position and size within ~5 % across the cut.
3. **Object-based / depth transition:** the camera travels through an object into the next world (into the head
   becomes the brain **[approved: dive]**; the data points rise with the camera **[approved: datafly]**; through the
   window into the dream **[approved: window]**).
4. **Light transition:** a light in shot A blooms and becomes the light of shot B (lid-bloom, flare, light-bar
   **[approved]**).
5. **Dip to dark** for time passing or a lamp going out **[approved]**. 0.5-0.7 s.
6. **Dissolve** only between two moments of the same idea, short (0.3-0.5 s) so nothing ghosts **[approved: stars 0.4 s]**.
7. **Whip** only for an energy shift into fast information, 0.3-0.4 s, with a whoosh **[approved at 18.3 s]**.

## Never
- A face that grows to fill the frame in a transition (the rejected "portal").
- A transition that shows the same character twice (push with two faces, rack with a big head over her figure).
- Spin swirls and random glitches.
- A graphic wipe that crosses a face; keep wipes under 0.5 s.
- The same transition kind twice in a row, or more than three times in a 60 s Short (except cuts).

## Sound with transitions
- Every non-cut transition has its own sound, placed by the sound's **sync point** on the visual peak
  (`sfx_catalog.py search` shows `sync@`). Cuts use a soft air or nothing.
- Sound bridges: let the next scene's ambience or score start 0.3-0.8 s before the cut (J-cut), or the previous
  scene's tail ring 0.3-0.5 s after it (L-cut). Never over a keyword's own spoken word.

## Implementation (approved engine)
`examples/lucid_dreaming_engine/film/build_film.py` `transition()` implements: lidbloom, pullthrough, darkcut,
portal (rejected), push, graphic, stars, dive, whip, datafly, lightbar, flare, spin (rejected), window, rack (as a
transition: rejected), and a dissolve fallback. Copy the engine into the new project; do not edit the archived copy.

## Transition plan check (before rendering)
For each join: A's last frame and B's first frame side by side + the midpoint frame. Reject if the midpoint shows
a doubled subject, a face larger than 40 % of the frame width, or text over a face.
