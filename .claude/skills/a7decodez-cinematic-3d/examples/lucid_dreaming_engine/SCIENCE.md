# Scientific accuracy notes (what each visual claims, and on what evidence)

## What the narration states, and how it is shown
| Time (s) | Narration says | On screen | Evidence level |
|---|---|---|---|
| 0-8 | You can be aware in a dream; the brain can be trained for it | ASLEEP / DREAMS / AWARE; BRAIN / CAN BE TRAINED | Established: lucid dreams are verified in the lab (pre-agreed eye signals during REM sleep, LaBerge and others). Training raises frequency (Aspy 2020 and earlier induction studies). |
| 10-15 | This is called Lucid Dreaming: knowing you are dreaming | LUCID DREAMING / AWARE THAT YOU ARE DREAMING | Definition. |
| 15-18 | Not just imagination; there is science behind it | JUST / NOT / IMAGINATION, SCIENCE; the prefrontal cortex lit on the model, labelled "MORE ACTIVE IN LUCID DREAMS (fMRI)" | Reported finding from small studies (Dresler et al. 2012, fMRI, lucid vs non-lucid REM: dorsolateral prefrontal and frontopolar cortex, plus parietal areas; Voss et al. 2009, EEG). Marked "(fMRI)" so it reads as a measured result, not a mechanism. |
| 18-26 | A 2020 study, 355 people, MILD and SSILD | 2020, 355 PARTICIPANTS, RESEARCH STUDY; MILD = Mnemonic Induction of Lucid Dreams, SSILD = Senses Initiated Lucid Dream | Aspy D.J. (2020) Findings From the International Lucid Dream Induction Study. Frontiers in Psychology 11:1746. N = 355. |
| 26-33 | Frequency rose from 5.3% to 15.8% | Two columns to scale (15.8 / 5.3 = 2.98), BASELINE WEEK / PRACTICE WEEK, ≈3×, source line ASPY 2020 · FRONTIERS IN PSYCHOLOGY | The paper's table, all participants: week 1 (baseline) 5.3%, week 2 (practice) 15.8%, p < 0.001. |
| 33-37 | MILD: before sleep, remind yourself repeatedly | MILD, SLEEP / BEFORE, REPEAT, REMIND YOURSELF | Describes the technique (LaBerge 1980s). |
| 46-50 | This does not mean you can control your dreams every night | NOT EVERY NIGHT / DREAM CONTROL | Matches the evidence: induction raises the chance; control and frequency are not guaranteed. |

## The brain model (blender/scripts/lib_brain.py)
- Two hemispheres separated by the longitudinal fissure, with frontal, temporal and occipital shape; the cerebellum
  under the back of the hemispheres; the brain stem in front of the cerebellum, below the centre.
- Landmarks drawn: the central sulcus (from just behind the midpoint of the top, down and forward) and the lateral
  (Sylvian) sulcus (rising backward above the temporal lobe), on the camera-facing surface only.
- Prefrontal cortex: the frontal lobe ahead of the motor and premotor strips, above the lateral sulcus.
- Removed: the old network of random glowing nodes and links (decorative, not anatomy), and the pulses spreading
  from the centre of the brain on "trained" (they implied a mechanism that is not established).
- It is a simplified model, not a scan: the folds (gyri) are a texture, not mapped gyri.

## Not shown, on purpose
- REM sleep and sleep stages: the narration does not mention them, so no sleep-stage diagram or REM label was
  added. (Lucid dreams occur mostly in REM sleep; a hypnogram could be added if the narration ever covers it.)
- No claim that lucid dreamers can control every aspect of a dream.
