# Motion graphics and keywords (whole film)

Code: `film/graphics.py` (the design system) and `GRAPHICS` / `GFX_SFX` in `film/timeline.py` (what appears when).
The sync sheet as a table: `analysis/keyword_sync.tsv`.

## Design language
- One family: Inter Display (titles, numbers) and Inter (labels), all capitals, tracked wide.
- Colours: bone for words, a grey for labels, cyan for science lines (callouts, study brackets, the frequency arc),
  amber only for awareness and the waking world (AWARE, RECOGNISE, the ~3x result, COMMENT).
- Sizes: key 88, title 74, mid 60, tech 72, numbers 112 / 150, labels 32 and 27.
- Motion: each glyph enters from blur to sharp while its tracking settles (about 0.3 s), and leaves the same way
  over 0.32 s when its idea ends. Rules draw from the centre. Nothing bounces.
- Safe area: everything sits inside 80 px side margins and clear of the top 180 px and bottom 300 px (Shorts UI).
- Depth: anatomical labels and the prefrontal callout are pinned to a 3D point of the brain (projected through
  the plate's camera), so they move with the camera. Numbers in the study scene ride on the light bars.

## Rules for the words
- English only. No Devanagari, no subtitles: a keyword is a word the narration says (or its English term),
  never something it does not say. REM and consciousness are not shown because the narration does not say them.
- A keyword never appears before its word is spoken: each starts on the measured onset of that word
  (`analysis/word_onsets_measured.tsv`, RMS and spectral flux snapped to the Whisper word, within 90 ms).
- Where English and Hindi order differ, each English word waits for its own Hindi word ("NOT JUST":
  JUST on सिर्फ, NOT on नहीं; the closing question appears on क्या).
- Spelled acronyms (M-I-L-D, S-S-I-L-D) appear one letter per spoken letter.
- Each word leaves when the idea it belongs to ends, before the next idea's first keyword.

## Keyword sync sheet
| In (s) | Keyword | Spoken word (onset s) | Out (s) |
|---|---|---|---|
| 1.252 | ASLEEP | सोते (1.252) | 4.4 |
| 2.493 | DREAMS | सपनों (2.493) | 4.4 |
| 3.403 | AWARE | होष (3.403) | 4.4 |
| 5.923 | BRAIN | दिमाग (5.923) | 7.86 |
| 6.793 | CAN BE TRAINED | ट्रेन (6.793) | 7.86 |
| 10.242 | LUCID | Lucid (10.242) | 14.8 |
| 10.512 | DREAMING | Dreaming, (10.512) | 14.8 |
| 12.782 | AWARE THAT YOU ARE DREAMING | समझ (12.782) | 14.8 |
| 15.332 | JUST | सिर्फ (15.332) | 17.12 |
| 16.043 | NOT | नहीं (16.043) | 17.12 |
| 15.652 | IMAGINATION | कल्पना (15.652) | 17.12 |
| 17.203 | SCIENCE | साइन्स (17.203) | 18.26 |
| 18.372 | 2020 | 2020 (18.372) | 22.3 |
| 19.622 | 355 | 355 (19.622) | 22.3 |
| 20.273 | PARTICIPANTS | लोगों (20.273) | 22.3 |
| 21.092 | RESEARCH STUDY | research (21.092) | 22.3 |
| 22.662 | M | M (22.662) | 26.2 |
| 22.922 | I | .I (22.922) | 26.2 |
| 23.120 | L | .L (23.192) | 26.2 |
| 23.260 | D | .L (23.192) | 26.2 |
| 23.712 | S | S (23.712) | 26.2 |
| 24.043 | S | .S (24.043) | 26.2 |
| 24.142 | I | .I (24.142) | 26.2 |
| 24.300 | L | .L (24.363) | 26.2 |
| 24.420 | D | .L (24.363) | 26.2 |
| 24.762 | MNEMONIC INDUCTION | तकनीकों (24.762) | 26.2 |
| 24.850 | OF LUCID DREAMS | तकनीकों (24.762) | 26.2 |
| 24.900 | SENSES INITIATED | तकनीकों (24.762) | 26.2 |
| 24.990 | LUCID DREAMS | का (25.212) | 26.2 |
| 27.492 | LUCID DREAM FREQUENCY | आवृत्ती, (27.492) | 32.9 |
| 28.262 | 5.3% | 5 (28.262) | 32.9 |
| 28.262 | BEFORE | 5 (28.262) | 32.9 |
| 30.453 | 15.8% | 15 (30.453) | 32.9 |
| 30.453 | AFTER | 15 (30.453) | 32.9 |
| 32.100 | ≈3× | तक (32.103) | 32.9 |
| 33.043 | M | M (33.043) | 36.92 |
| 33.303 | I | .I (33.303) | 36.92 |
| 33.473 | L | .L (33.473) | 36.92 |
| 33.603 | D | .D. (33.603) | 36.92 |
| 33.800 | MNEMONIC INDUCTION OF LUCID DREAMS | .D. (33.603) | 36.92 |
| 34.333 | SLEEP | सोने (34.333) | 35.2 |
| 34.812 | BEFORE | पहले (34.812) | 35.2 |
| 35.233 | REPEAT | बार (35.233) | 36.92 |
| 35.533 | REPEAT | बार (35.533) | 36.92 |
| 36.163 | REMIND YOURSELF | याद (36.163) | 36.92 |
| 39.403 | RECOGNISE | पहचानना (39.403) | 41.62 |
| 40.492 | THE DREAM | सपना (40.492) | 41.62 |
| 44.573 | MORE LIKELY | समभावना (44.573) | 45.86 |
| 47.433 | NOT | नहीं (47.433) | 50.4 |
| 47.713 | GUARANTEED | कि (47.713) | 50.4 |
| 48.133 | EVERY NIGHT | हर (48.133) | 50.4 |
| 50.843 | IMAGINE | सोचो, (50.843) | 55.4 |
| 56.693 | WHAT | क्या (56.693) | 58.62 |
| 56.780 | WOULD | क्या (56.693) | 58.62 |
| 56.860 | YOU | क्या (56.693) | 58.62 |
| 56.950 | DO | करोगे (56.873) | 58.62 |
| 57.030 | FIRST? | करोगे (56.873) | 58.62 |
| 57.543 | COMMENT | कौमेंट (57.543) | 58.62 |

Letters L and D of MILD and SSILD fall inside one Whisper token; their onsets were read from the audio envelope.
The acronym expansions are staggered 0.09 to 0.2 s after their first word, once the acronym is complete.

## Other graphics
| At (s) | Kind |
|---|---|
| 6.79 | dots |
| 10.66 | rule |
| 17.4 | callout |
| 18.372 | brackets |
| 27.7 | rule |
| 31.75 | arc |
| 33.75 | rule |
| 45.153 | chevron |
| 47.95 | rule |
| 57.7 | rule |

## Sounds of the graphics (`cinematic_layer` in `film/sound.py`)
| At (s) | Kind |
|---|---|
| 3.403 | aware_word |
| 5.923 | word |
| 10.242 | title |
| 12.782 | label |
| 17.203 | word |
| 17.400 | callout |
| 18.372 | card |
| 19.622 | word |
| 24.762 | label |
| 27.492 | label |
| 30.453 | count |
| 31.750 | arc |
| 33.800 | label |
| 35.233 | word |
| 35.533 | echo |
| 39.403 | aware_word |
| 44.573 | word |
| 45.153 | chevron |
| 50.843 | word |
| 56.693 | word |

word: a soft high air swoosh. aware_word: a sparkle. label: a short high blip. callout: two blips (line out,
label in). card: a scan sweep. count: a rising tone under the counting number. arc: a rising tone and a sparkle on
the result. echo: a low blip. chevron: a short rising tone. The title "Lucid Dreaming" is scored by the hit.
