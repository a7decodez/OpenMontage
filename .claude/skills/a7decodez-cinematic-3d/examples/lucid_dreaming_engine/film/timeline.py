"""The film's edit (v3 opening, v2 after 11.16 s), in narration time (seconds). Shot boundaries sit on the beats in analysis/timing_sheet.json,
reveals on the narrator's word and letter onsets (analysis/words_whisper.json). Used by build_film.py (picture) and
sound.py (score and effects), so picture, text and sound stay in sync. The v1 edit is kept in film/_v1/.

Moves (see motion.py): k zoom, tz dolly in (m), tx/ty truck/pedestal (m), pa/pb pan/tilt.
Every cut has its own motivated transition (AUDIT.md section 4); no technique is used twice in a row.
"""
DURATION = 58.88
FPS = 30

# tin = transition INTO the shot, centred on its start: (kind, duration)
SHOTS = [
    # ---- THE OPENING v3 (0-11.16 s): one journey, physical world -> her mind -> the dream. Times are the narration's
    #      measured onsets (film/OPENING_V3.md has the full map); frame = round(t * 30).
    # 0.00-1.12 "क्या तुम जानते हो," - darkness; a cloud's shadow slides off and moonlight finds a glass of water on her
    #      nightstand (macro, a slow push): mystery, nothing explained yet
    # 1.12 "तुम" focus racks through the glass to her face beyond; 1.25 "सोते" she is asleep; the camera rises off the
    #      glass and pushes toward her face, accelerating into the cut
    dict(id="V01", plate="bed_glass", start=0.00, end=2.50, tin=("cut", 0),
         keys=[(0.00, dict(k=1.30, pa=-0.060, pb=0.285)), (1.12, dict(k=1.37, pa=-0.060, pb=0.275, ease="out")),
               (1.90, dict(k=0.98, pa=0.004, pb=0.060, ease="inout")), (2.50, dict(k=1.18, pa=0.030, pb=-0.030, ease="in"))],
         grade="night", fx=["light_reveal", "motes_room"]),
    # 2.50 "सपनों" cut on the movement into the closed eye (the push carries through); 3.40 "होश" amber awareness
    #      gathers on the eyelid
    # v6h: her lids part on "होश" (3.40), hold, and her eye opens on "आ सकते" (3.80-4.18), held open on "हो?"; was 3.72-4.30, as if she has become aware inside the dream (artistic)
    dict(id="V02", plate="act_wake", start=2.50, end=4.33, tin=("cut", 0),
         keys=[(2.50, dict(k=0.94, pb=-0.010, pa=-0.012, roll=-1.6)), (3.40, dict(k=1.03, tz=0.010, pb=-0.012, pa=0.0, roll=-0.4, ease="out")), (4.33, dict(k=1.10, tz=0.020, pb=-0.016, pa=0.012, roll=0.8, ease="smooth"))],
         grade="dream", fx=["aware_glint_340", "motes_room"]),   # v6g: a moonlit, dreamlike close-up (was a soft macro)
    # 4.33 (inside the pause after the question) a cut carried by her breath; "और इतना ही नहीं," the camera eases back to
    #      her whole head; 5.40-5.92 the network lights up inside it, full on "दिमाग"; the camera leans in
    dict(id="V03", plate="bed_face", start=4.33, end=6.12, tin=("cut", 0), breath=True,
         keys=[(4.33, dict(k=1.10, pa=-0.036, pb=-0.060)), (5.25, dict(k=1.00, pa=-0.030, pb=-0.055, ease="out")),
               (5.51, dict(k=1.00, pa=-0.030, pb=-0.055)), (6.12, dict(k=1.18, tz=0.06, pa=-0.036, pb=-0.066, ease="in"))],   # v7: less push (her eye filled the frame)
         grade="night", fx=["xray_540"]),
    # 5.92-6.32 the camera goes into her head and through the network; 6.12 the whole brain, pulling back out of it,
    #      complete on "ट्रेन" (6.79): pulses run through it on the narrator's beats (training, again and again)
    dict(id="V04", plate="b3d", start=6.12, end=8.12, tin=("dive", 0.40), grade="brain", fx=[],
         # v3: a true 3D camera. Out of her head the brain is still the x-ray glass she carried; it resolves into anatomy
         # as the camera pulls back and orbits (6.30-6.80), and on "ट्रेन" a scan plane passes through it, once per beat
         cam=[(6.12, dict(az=-74.0, el=24.0, dist=0.95, fov=36.0, tz=0.02, sy=60.0)), (6.80, dict(az=-62.0, el=20.0, dist=2.05, ease="out")),
              (8.12, dict(az=-48.0, el=19.0, dist=2.10, ease="smooth"))],     # v4b: the orbit keeps going
         st=[(6.12, dict(xray=1.0, sulci=0.6, scan=0.0, hud=0.0)), (6.30, dict(xray=1.0, sulci=0.6, scan=0.0, hud=0.0)),
             (6.85, dict(xray=0.0, sulci=0.0, scan=0.0, hud=0.6, ease="smooth")), (8.12, dict(xray=0.0, sulci=0.0, scan=0.0, hud=0.6))],
         scan=(6.79, 7.08, 7.22, 7.52)),
    # 7.92-8.32 (the pause after "है।") the camera flies on into the network and its lights become the dream's stars;
    #      a crane down from the sky finds her on the lake, landing on "अनुभव" (9.02), when a ring of light leaves her feet
    dict(id="V05", plate="dream_wide", start=8.12, end=10.10, tin=("stars", 0.40),
         keys=[(8.12, dict(k=1.60, pb=-0.240)), (9.02, dict(k=0.92, pb=0.0, ease="out")), (10.10, dict(k=0.97, tz=0.30, ease="smooth"))],
         grade="dream", fx=["motes_dream", "ring_lake_902"]),
    # 10.233 "Lucid": cut to her, low, the moon behind her head; she opens her eyes and the light in her palm turns amber
    #      (awareness inside the dream); the camera arcs around her (separate layers, so the world turns behind her)
    dict(id="V06", plate="dream_hero", start=10.10, end=11.167, tin=("cut", 0),   # rev2: 0.13 s ahead of "Lucid", so she is there when the word lands
         keys=[(10.10, dict(k=0.98, tx=-0.075, pa=-0.031)), (11.167, dict(k=1.04, tx=0.030, pa=0.012, ease="lin"))],
         grade="dream", fx=["motes_dream", "lower_shade"]),
    # the rest of the sentence ("जिसमें तुम सपने के अंदर ही समझ जाते हो...") on the medium close-up
    dict(id="B03b", plate="act_realise", start=11.167, end=15.02, tin=("cut", 0),   # v7: a clean cut on the beat (the face-locked push showed two faces)   # rev2: one continuous move, pushed into from the reveal
         keys=[(10.95, dict(k=0.88, pa=-0.040, pb=0.012)), (15.02, dict(k=1.02, tz=0.26, pa=-0.034, pb=0.004, ease="out"))],   # v4: she stands left of the plate centre; keep her and the raised hand framed
         grade="dream", fx=["motes_dream_stop", "palm_ring_1274", "palm_glow_1274"]),
    # the motes condense into the network (luminance dissolve); an orbit around the brain
    dict(id="B04", plate="b3d", start=15.02, end=18.32, tin=("lidbloom", 0.70), grade="brain", fx=[],
         # v3: "not just imagination - there is science": the side of the brain, its lobes divided by the central and
         # lateral sulci (15.50); the others recede and the frontal lobe remains (16.10); the camera orbits to the front
         # three-quarter and the prefrontal cortex lights on both hemispheres (16.60), held through "साइंस"
         cam=[(15.02, dict(az=-112.0, el=5.0, dist=2.45, fov=34.0, sy=40.0)), (16.10, dict(az=-86.0, el=12.0, dist=1.95, ease="smooth")),
              (17.20, dict(az=-46.0, el=22.0, dist=2.15, ease="inout")), (18.32, dict(az=-36.0, el=27.0, dist=1.85, ease="smooth"))],
         st=[(15.02, dict(lobes=0.0, sulci=0.0, frontal=0.0, pfc=0.0, hud=0.5)), (15.50, dict(lobes=0.0, sulci=0.0, frontal=0.0, pfc=0.0, hud=0.5)),
             (15.95, dict(lobes=1.0, sulci=0.8, frontal=0.0, pfc=0.0, hud=0.5, ease="smooth")), (16.10, dict(lobes=1.0, sulci=0.8, frontal=0.0, pfc=0.0, hud=0.5)),
             (16.55, dict(lobes=0.0, sulci=0.25, frontal=1.0, pfc=0.0, hud=0.3, ease="smooth")), (16.60, dict(lobes=0.0, sulci=0.25, frontal=1.0, pfc=0.0, hud=0.3)),
             (17.30, dict(lobes=0.0, sulci=0.0, frontal=0.55, pfc=1.0, hud=0.2, ease="smooth")), (18.32, dict(lobes=0.0, sulci=0.0, frontal=0.55, pfc=1.0, hud=0.2))]),
    # whip tilt down from the mind to the people; then a slow crane descent over the field
    dict(id="B05", plate="crowd", start=18.32, end=22.55, tin=("whip", 0.40),
         keys=[(18.32, dict(k=0.88, pb=-0.05, pa=-0.035, roll=-2.0)), (19.30, dict(k=0.90, pb=0.0, pa=-0.02, roll=-1.0, ease="out")), (22.55, dict(k=0.98, tz=1.8, pa=0.03, roll=1.2, ease="smooth"))],
         grade="data", fx=["sweep_1964", "motes_data", "top_shade", "top_shade", "heads"]),
    # v3: each person becomes a point of data: dots land on all 355 heads (21.9), the camera rises to straight down
    #     (the dots fly with it from one camera to the other), and the study's techniques are named over the dataset
    dict(id="B05b", plate="crowd_top", start=22.55, end=26.36, tin=("datafly", 0.60),
         keys=[(22.25, dict(k=0.92, roll=-2.2)), (26.36, dict(k=1.10, pa=0.006, roll=3.0, ease="inout"))],     # v4b: the overhead turns
         grade="data", fx=["heads", "top_shade", "scanring_2538"]),
    # a scan band of light sweeps up and reveals the lab; a slow lateral truck along the bench
    dict(id="B06", plate="sci", start=26.36, end=33.04, tin=("lightbar", 0.60),
         keys=[(26.36, dict(k=0.86, pa=0.0, pb=0.012, roll=-1.0)), (28.10, dict(k=1.14, pa=-0.080, pb=0.004, roll=-0.4, ease="smooth")),
               (29.50, dict(k=1.16, pa=-0.083, pb=0.0, roll=0.0, ease="smooth")), (30.50, dict(k=1.14, pa=0.080, pb=-0.006, roll=0.5, ease="inout")),
               (33.04, dict(k=1.22, pa=0.090, pb=-0.024, roll=1.0, ease="smooth"))], grade="lab", fx=["motes_lab", "meniscus", "rack_lab"]),   # v3: focus racks from the baseline column to the practice column on "15"   # no parallax: depth on glass doubles its edges
    # the column's glow becomes the diya flame (graphic match); a slow dolly past the lamp
    dict(id="B07a", plate="bed_mild", start=33.04, end=37.00, tin=("graphic", 0.45),   # v7: shorter (the tall column lay across her face)
         keys=[(33.04, dict(k=0.88, pa=-0.020, roll=-0.6)), (37.00, dict(k=1.08, pa=0.016, pb=-0.010, roll=0.5, ease="smooth"))],
         grade="night_warm", fx=["lamp_flicker", "motes_room", "top_shade"]),
    # the lamp clicks off; a beat of darkness carried by sound; the eye again
    dict(id="B07b", plate="bed_eye", start=37.00, end=38.10, tin=("darkcut", 0.70),
         keys=[(37.00, dict(k=0.92, pb=0.01)), (38.10, dict(k=1.00, tz=0.02, pb=0.0, ease="in"))], grade="night", fx=["eye_light_B07"]),
    # the line of the closed eye opens like a slit into the dream: the clock over her palm
    dict(id="B08", plate="act_check", start=38.10, end=41.733, tin=("lidbloom", 0.80),   # v7: light blooms from the dark into the dream (the portal grew her face into the frame)
         keys=[(38.10, dict(k=0.88, tx=0.020, pa=-0.024)), (41.733, dict(k=1.00, tz=0.20, tx=-0.008, pa=0.008, ease="smooth"))],
         grade="dream", fx=["motes_dream", "clock_ring_3940", "palm_glow_4384"]),
    # v3 callback: "इससे ... पहचानने की संभावना" - back to the lucid moment: her eyes open on "पहचानने" (43.86), the
    #     same moment, the same harp, as at "Lucid Dreaming"; the camera arcs around her (layers)
    dict(id="B08b", plate="dream_hero2", start=41.733, end=45.96, tin=("flare", 0.50), eyes=43.86,
         keys=[(41.60, dict(k=1.00, tx=-0.030, pa=-0.010)), (45.96, dict(k=0.97, tx=-0.050, pa=-0.018, ease="smooth"))],   # v7c: a smaller arc keeps her hand in frame
         grade="dream", fx=["motes_dream", "lower_shade"]),
    # time spins out (rotational whip) into the dark room; a slow pull back: "not guaranteed"
    dict(id="B09", plate="bed_wide", start=45.96, end=50.62, tin=("darkcut", 0.56),   # v7: the dream dims into the dark room (the spin smeared it into a swirl) breath=True,
         keys=[(45.96, dict(k=0.98, tz=0.55, pa=0.02, roll=1.4)), (50.62, dict(k=0.88, tz=0.0, pa=-0.02, roll=-1.0, ease="out"))], grade="night_dark", fx=["motes_room", "nights"]),   # v3: moonlight crosses the bed night after night
    # through the bedroom window into the dream; a long push to the moon that lands in the bloom frame 0 opens from
    dict(id="B10", plate="act_turn", start=50.62, end=54.323, tin=("window", 0.90),
         keys=[(50.62, dict(k=0.86, pa=-0.05, roll=-1.0)), (54.323, dict(k=1.02, pa=-0.12, pb=-0.03, tz=0.10, roll=0.5, ease="smooth"))],   # v7b: her face kept off the hazy frame edge
         grade="dream", fx=["motes_dream", "ring_feet_5366", "moon_glow_5366"]),
    # v3 ending: the opening's crane in reverse - from her on the lake up to the moon, which blooms into frame 0
    dict(id="B11", plate="act_fly", start=54.323, end=58.88, tin=("cut", 0),   # v7: a cut (the rack showed her twice, a blurred head over her whole figure)
         keys=[(54.323, dict(k=1.02, pb=0.0, tz=0.20)), (56.69, dict(k=1.10, pb=-0.10, ease="inout")), (58.88, dict(k=1.85, pb=-0.26, pa=0.10, ease="in"))],
         grade="dream", fx=["motes_dream", "moon_glow_5366", "end_bloom"]),
]

# ---------------------------------------------------------------- motion graphics (film/graphics.py, film/MOTION_GRAPHICS.md)
# English only, and only for what the narration says (or, for the three science notes, what it refers to).
# Every time is a measured onset of the spoken word (analysis/word_onsets_measured.tsv). parts: (first char, end char,
# onset). t1: the moment the concept ends; the graphic leaves over the 0.32 s before it. Safe area: x 90..990, y 160..1530.
def P(text, t):
    return [(0, len(text), t)]


def L(*ts):        # spelled letters, one onset each
    return [(i, i + 1, t) for i, t in enumerate(ts)]


GRAPHICS = [
    # rev2b: a golden 3D question mark stands on the rim of the glass: it spins in on "क्या" (0.07), lands as the light
    #        reveals the room (0.49), goes soft with the glass when focus racks to her face (1.12), leaves on the cut (2.50)
    dict(kind="qmark", t0=0.07, land=0.49, t1=2.50, pos=(540, 1290), scale=1.0, glass=dict(rim=(682, 1578), x0=410, x1=955, body=(682, 1720), frac=0.36)),
    # the hook: three words that answer the question as she asks it (asleep / dreams / aware)
    dict(kind="text", text="ASLEEP", style="mid_l", pos=(540, 300), parts=P("ASLEEP", 1.252), t1=4.40),
    dict(kind="text", text="DREAMS", style="mid_l", pos=(540, 384), parts=P("DREAMS", 2.493), t1=4.40),
    dict(kind="text", text="AWARE", style="key", pos=(540, 498), parts=P("AWARE", 3.403), t1=4.40, color="amber"),
    # the mind: BRAIN as the network lights inside her head; "can be trained" with one beat per pulse
    dict(kind="text", text="BRAIN", style="key", pos=(540, 1452), parts=P("BRAIN", 5.923), t1=7.86),
    dict(kind="text", text="CAN BE TRAINED", style="label", pos=(540, 1516), parts=P("CAN BE TRAINED", 6.793), t1=7.86),
    dict(kind="dots", cx=540, y=1568, times=(6.79, 7.08, 7.22, 7.52), t0=6.79, t1=7.86),
    # the name, and what it means, on "समझ" (12.78)
    dict(kind="text", text="LUCID DREAMING", style="title", pos=(540, 1380), parts=[(0, 5, 10.242), (6, 14, 10.512)], t1=14.80),
    dict(kind="rule", cx=540, y=1414, half=330, t0=10.66, t1=14.80),
    dict(kind="text", text="AWARE THAT YOU ARE DREAMING", style="label", pos=(540, 1466), parts=P("AWARE THAT YOU ARE DREAMING", 12.782), t1=14.80),
    # not just imagination: science (and where: the prefrontal cortex, more active in lucid dreams)
    dict(kind="text", text="NOT JUST", style="label", pos=(540, 300), parts=[(4, 8, 15.332), (0, 3, 16.043)], t1=17.12),
    dict(kind="text", text="IMAGINATION", style="key_l", pos=(540, 392), parts=P("IMAGINATION", 15.652), t1=17.12),
    dict(kind="text", text="SCIENCE", style="key", pos=(540, 360), parts=P("SCIENCE", 17.203), t1=18.26),
    # v3: labels pinned to the 3D anatomy (brain3d.py): the frontal lobe first, then the prefrontal cortex inside it
    dict(kind="callout3d", P=(-0.386, 0.182, 0.120), lx=170, ly=1540, text="FRONTAL LOBE", sub="AHEAD OF THE CENTRAL SULCUS", t0=16.02, t1=16.62),
    dict(kind="callout3d", P=(-0.330, 0.363, 0.105), lx=170, ly=1520, text="PREFRONTAL CORTEX",
         sub="MORE ACTIVE IN LUCID DREAMS", note="PRELIMINARY fMRI EVIDENCE", t0=16.66, t1=18.30),
    # the study
    dict(kind="brackets", rect=(150, 150, 930, 615), t0=18.372, t1=22.30),
    dict(kind="text", text="2020", style="year", pos=(540, 300), parts=P("2020", 18.372), t1=22.30),
    dict(kind="text", text="355", style="num", pos=(540, 436), parts=P("355", 19.622), t1=22.30),
    dict(kind="text", text="PARTICIPANTS", style="mid_l", pos=(540, 520), parts=P("PARTICIPANTS", 20.273), t1=22.30),
    dict(kind="text", text="RESEARCH STUDY", style="label", pos=(540, 580), parts=P("RESEARCH STUDY", 21.092), t1=22.30),
    dict(kind="text", text="MILD", style="tech", pos=(320, 1330), parts=L(22.662, 22.922, 23.12, 23.26), t1=26.20),
    dict(kind="text", text="SSILD", style="tech", pos=(752, 1330), parts=L(23.712, 24.043, 24.142, 24.30, 24.42), t1=26.20),
    dict(kind="text", text="MNEMONIC INDUCTION", style="label_s", pos=(320, 1398), parts=P("MNEMONIC INDUCTION", 24.762), t1=26.20),
    dict(kind="text", text="OF LUCID DREAMS", style="label_s", pos=(320, 1430), parts=P("OF LUCID DREAMS", 24.85), t1=26.20),
    dict(kind="text", text="SENSES INITIATED", style="label_s", pos=(752, 1398), parts=P("SENSES INITIATED", 24.90), t1=26.20),
    dict(kind="text", text="LUCID DREAMS", style="label_s", pos=(752, 1430), parts=P("LUCID DREAMS", 24.99), t1=26.20),
    # fact-check: the study tested techniques in combination (Aspy 2020), shown on "परीक्षन" (tested), carried into the chart
    dict(kind="text", text="TECHNIQUES TESTED IN COMBINATION", style="label_s", pos=(540, 214), parts=P("TECHNIQUES TESTED IN COMBINATION", 25.383), t1=27.10),
    dict(kind="text", text="MILD · SSILD · WBTB · REALITY TESTING", style="label_s", pos=(540, 254), parts=P("MILD · SSILD · WBTB · REALITY TESTING", 25.55), t1=27.10),
    # fact-check: the brain is an illustration, not a scan
    dict(kind="text", text="SIMPLIFIED ANATOMICAL MODEL", style="label_s", pos=(540, 206), parts=P("SIMPLIFIED ANATOMICAL MODEL", 6.45), t1=7.86, color="grey"),
    dict(kind="text", text="SIMPLIFIED ANATOMICAL MODEL", style="label_s", pos=(540, 206), parts=P("SIMPLIFIED ANATOMICAL MODEL", 15.40), t1=18.26, color="grey"),
    dict(kind="text", text="EACH DOT = ONE PARTICIPANT", style="label_s", pos=(540, 1500), parts=P("EACH DOT = ONE PARTICIPANT", 22.30), t1=25.30, color="grey"),
    # the result: frequency, before and after, about three times
    dict(kind="text", text="MEAN LUCID DREAM FREQUENCY", style="label", pos=(540, 268), parts=[(5, 26, 27.492), (0, 4, 27.70)], t1=32.90),
    dict(kind="rule", cx=540, y=294, half=330, t0=27.70, t1=32.90),
    dict(kind="text", text="5.3%", style="stat", pos="cyl_a", parts=P("5.3%", 28.262), t1=32.90),
    dict(kind="text", text="BASELINE WEEK", style="label_s", pos=("cyl_a", -78), parts=P("BASELINE WEEK", 28.262), t1=32.90),
    dict(kind="text", text="15.8%", style="stat_accent", pos="cyl_b", parts=P("15.8%", 30.453), t1=32.90, count=(5.3, 15.8)),
    dict(kind="text", text="PRACTICE WEEK", style="label_s", pos=("cyl_b", -86), parts=P("PRACTICE WEEK", 30.453), t1=32.90),
    dict(kind="text", text="ASPY 2020 · FRONTIERS IN PSYCHOLOGY", style="label_s", pos=(540, 222), parts=P("ASPY 2020 · FRONTIERS IN PSYCHOLOGY", 27.80), t1=32.90),   # the source of the figures
    dict(kind="arc", t0=31.75, t1=32.90),
    dict(kind="text", text="≈3×", style="mid", pos=("arc_mid", -40), parts=P("≈3×", 32.10), t1=32.90, color="amber"),
    # MILD, as it is taught: before sleep, repeated, a reminder to yourself
    dict(kind="text", text="MILD", style="tech", pos=(540, 300), parts=L(33.043, 33.303, 33.473, 33.603), t1=36.92),
    dict(kind="rule", cx=540, y=338, half=150, t0=33.75, t1=36.92),
    dict(kind="text", text="MNEMONIC INDUCTION OF LUCID DREAMS", style="label_s", pos=(540, 384), parts=P("MNEMONIC INDUCTION OF LUCID DREAMS", 33.80), t1=36.92),
    dict(kind="text", text="BEFORE SLEEP", style="mid_l", pos=(540, 1430), parts=[(7, 12, 34.333), (0, 6, 34.812)], t1=35.20),
    # v4b: "बार बार खुदको याद दिलाया जाता है" - the MILD intention itself, said again and again before sleep
    dict(kind="text", text="I WILL KNOW I'M DREAMING", style="label", pos=(540, 1330), parts=P("I WILL KNOW I'M DREAMING", 35.233), t1=36.92, color="grey"),
    dict(kind="text", text="I WILL KNOW I'M DREAMING", style="label", pos=(540, 1400), parts=P("I WILL KNOW I'M DREAMING", 35.533), t1=36.92),
    dict(kind="text", text="I WILL KNOW I'M DREAMING", style="label", pos=(540, 1470), parts=P("I WILL KNOW I'M DREAMING", 35.823), t1=36.92, color="amber"),
#v4b replaced by the intention:     dict(kind="text", text="REPEAT", style="mid", pos=(540, 1430), parts=P("REPEAT", 35.233), t1=36.92),
#v4b replaced by the intention:     dict(kind="text", text="REPEAT", style="mid_l", pos=(540, 1356), parts=P("REPEAT", 35.533), t1=36.92, color="grey"),
#v4b replaced by the intention:     dict(kind="text", text="REMIND YOURSELF", style="label", pos=(540, 1494), parts=P("REMIND YOURSELF", 36.163), t1=36.92),
    # the intention: recognise the dream; it becomes more likely
    dict(kind="text", text="RECOGNISE", style="key", pos=(540, 330), parts=P("RECOGNISE", 39.403), t1=41.62, color="amber"),
    dict(kind="text", text="THE DREAM", style="mid_l", pos=(540, 420), parts=P("THE DREAM", 40.492), t1=41.62),
    dict(kind="text", text="MORE LIKELY", style="key_l", pos=(540, 360), parts=P("MORE LIKELY", 44.573), t1=45.86),
    dict(kind="chevron", cx=540, y=232, t0=45.153, t1=45.86),
    # but not every night
    dict(kind="text", text="NOT EVERY NIGHT", style="mid", pos=(540, 1240), parts=[(0, 3, 47.433), (4, 15, 48.133)], t1=50.40),
    dict(kind="rule", cx=540, y=1274, half=280, t0=47.95, t1=50.40),
    dict(kind="text", text="DREAM CONTROL", style="label", pos=(540, 1322), parts=[(6, 13, 49.393), (0, 5, 49.55)], t1=50.40),
    # the close
    dict(kind="text", text="IMAGINE", style="key_l", pos=(540, 520), parts=P("IMAGINE", 50.843), t1=55.40),
    dict(kind="text", text="WHAT WOULD YOU", style="mid", pos=(540, 488),
         parts=[(0, 4, 56.693), (5, 10, 56.78), (11, 14, 56.86)], t1=58.62),   # on "क्या": the question word
    dict(kind="text", text="DO FIRST?", style="mid", pos=(540, 572),
         parts=[(0, 2, 56.95), (3, 9, 57.03)], t1=58.62),
    dict(kind="text", text="COMMENT", style="cta", pos=(540, 1300), parts=P("COMMENT", 57.543), t1=58.62),
    dict(kind="rule", cx=540, y=1334, half=200, t0=57.70, t1=58.62, col="amber"),
]
KEYWORDS = []   # (v2) superseded by GRAPHICS

# sounds for the graphics: only where a graphic carries a beat of its own (sound.py)
GFX_SFX = [(3.403, "aware_word"), (5.923, "word"), (10.242, "title"), (12.782, "label"), (17.203, "word"), (16.60, "callout"),
           (18.372, "card"), (19.622, "word"), (24.762, "label"), (27.492, "label"), (30.453, "count"), (31.75, "arc"),
           (33.80, "label"), (35.233, "word"), (35.533, "echo"), (39.403, "aware_word"), (44.573, "word"), (45.153, "chevron"),
           (49.393, "label"), (50.843, "word"), (56.693, "word")]

# moments the sound follows (besides every transition, which sound.py also scores)
EVENTS = [
    (3.40, "aware"), (9.02, "ring"), (12.74, "chime"), (17.203, "pulse"), (18.32, "boom"),
    (20.273, "tick"), (22.662, "letter"), (22.922, "letter"), (23.12, "letter"), (23.26, "letter"),
    (23.712, "letter"), (24.043, "letter"), (24.142, "letter"), (24.30, "letter"), (24.42, "letter"),
    (28.262, "tick"), (33.043, "letter"), (33.303, "letter"), (33.473, "letter"), (33.603, "letter"),
    (36.55, "click"), (39.44, "clock_start"), (43.84, "chime"), (45.70, "clock_stop"), (47.433, "low"), (53.66, "chime"), (57.543, "pop"),
]
HEARTBEAT = (26.36, 33.04)      # a slow heartbeat under the study
SILENCE = (47.30, 47.95)         # the score drops out on "नहीं"
DIPS = [(4.20, 4.50, 0.25), (7.92, 8.10, 0.35), (8.28, 8.62, 0.30), (9.94, 10.08, 0.15), (10.36, 10.82, 0.55), (12.85, 13.25, 0.6), (43.95, 44.85, 0.55), (53.85, 54.65, 0.5)]   # breaths in the pauses, before "Lucid", and room for "Dreaming"
# narration beats the v3 opening is cut to (measured onsets in seconds, see film/OPENING_V3.md)
BEATS = dict(tum=1.12, sote=1.25, sapno=2.49, hosh=3.40, q_end=4.18, aur=4.53, tumhara=5.51, dimag=5.92, train=6.79,
             bhi=7.08, kiya=7.22, ja=7.52, s_end=7.90, is_=8.31, anubhav=9.02, lucid=10.242, dreaming=10.512, ld_end=10.79, next=11.16)
TRAIN_PULSES = (6.79, 7.08, 7.22, 7.52)   # the network fires on the narrator's beats: "ट्रेन", "भी", "किया", "जा"
