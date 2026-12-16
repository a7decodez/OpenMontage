"""S2 · B03 (8.30–15.02 s; awareness on "समझ" at 12.74 s) · the dreamer realises she is dreaming.
Medium close-up, 85 mm f/1.8. She stands ankle-deep in a mirror-still dream lake under a violet night sky; fragments
of her own bedroom float behind her (continuity with S1). Symbolic.
"""
import bpy, os, math, random, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import *

opt = args(); sc = reset(); random.seed(5)
WATER_Z = 0.07

# ---------- character ----------
arm, body = load_character(loc=(0, 0, 0), rot_z=-22)  # turned a little toward camera-right
bpy.context.view_layer.update()
R = lambda v: Vector(v)
pose_world(arm, "Spine", (0.0, 0.02, 1))
pose_world(arm, "Spine1", (0.0, -0.03, 1))
pose_world(arm, "Spine2", (0.0, -0.05, 1))
pose_world(arm, "Neck", (0.02, -0.12, 1))
# left arm (her left = +X when facing -Y) hangs relaxed
pose_world(arm, "LeftArm", (0.16, 0.04, -1))
pose_world(arm, "LeftForeArm", (0.08, -0.10, -1))
pose_world(arm, "LeftHand", (0.05, -0.08, -1))
# right arm: upper arm down and forward, forearm rising, palm up at chest height
pose_world(arm, "RightArm", (-0.10, -0.42, -0.90))
pose_world(arm, "RightForeArm", (0.30, -0.88, 0.36), up=(-0.5, 0, 0.85))
pose_world(arm, "RightHand", (0.30, -0.95, 0.02), up=(-1, 0, 0))   # palm up (checked numerically)
curl_fingers(arm, "Right", 0.18, 0.1); curl_fingers(arm, "Left", 0.35, 0.2)
for k, v in {"browInnerUp": 0.35, "eyeWideLeft": 0.22, "eyeWideRight": 0.22, "jawOpen": 0.06, "eyeBlinkLeft": 0.22, "eyeBlinkRight": 0.22}.items():
    shape(body, k, v)
bpy.context.view_layer.update()
palm = (bone_head(arm, "RightHand") + bone_tail(arm, "RightHand")) / 2
# aim the head so her face turns down toward the palm (blend of 'look at palm' and 'up', so the neck stays natural)
hd = bone_head(arm, "Head"); look = (palm - hd).normalized()
pose_world(arm, "Head", (look * 0.33 + Vector((0, 0, 1)) * 0.85).normalized())
import os
EYE_X = float(os.environ.get("EYE_X", "-6")); EYE_Z = float(os.environ.get("EYE_Z", "-4"))   # v6e: was -14,-9 (her irises rolled under the lids)   # down and toward the palm (checked on a close-up)
for eb in ("LeftEye", "RightEye"):   # small gaze offset toward the palm, in the eye bone's own axes
    pb = arm.pose.bones.get(eb)
    if pb: pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(EYE_X), 0, math.radians(EYE_Z))
bpy.context.view_layer.update()
eye = (bone_head(arm, "LeftEye") + bone_head(arm, "RightEye")) / 2
print("PALM", tuple(round(c, 3) for c in palm), "EYE", tuple(round(c, 3) for c in eye))

sleepwear(body, color=(0.16, 0.165, 0.18))
CHAR_OBJS = set(bpy.data.objects)          # v3 hero layers: everything that is her (body, clothes, rig)
EYES = os.environ.get("EYES", "")          # v3 hero: "closed" (still dreaming) or "open" (lucid)
if EYES == "closed":
    for k_ in ("eyeBlinkLeft", "eyeBlinkRight"): shape(body, k_, 1.0)
    bpy.context.view_layer.update()
MOON_AT = None

# ---------- camera: 85 mm f/1.8, MCU, subject on the left third ----------
SHOT = os.environ.get("SHOT", "mcu")
clock_pos = palm + Vector((0.0, -0.02, 0.17))
if SHOT == "mcu":
    target = R((0.0, 0.0, 1.30))
    target = target + Vector((0.94, -0.35, 0)) * 0.08   # aim right of her so she sits on the left third (v6c: less, her face had slid out of frame)
    cam = camera(sc, (-1.05, -2.85, 1.38), target, lens=85, fstop=2.8, focus=eye)   # v6d: f/2.8, her whole face sharp
elif SHOT == "wide":     # establishing: she stands small on the endless lake under the dream moon
    cam = camera(sc, (-1.1, -3.5, 0.65), (0.4, 1.6, 1.64), lens=32, fstop=5.6, focus=eye)   # she fills ~40% of the height, horizon on the lower third
elif SHOT == "clock":    # B08: a clock floats over her palm; she studies it
    cam = camera(sc, (0.55, -2.45, 1.48), tuple(clock_pos * 0.6 + eye * 0.4 + Vector((0.02, 0, 0.0))), lens=85, fstop=3.2, focus=eye)   # v6d: focus on her eyes (the clock had the focus, her face was soft)
elif SHOT == "hero":     # v3 "Lucid": low, close to the water, looking up at her; the moon behind her head
    hc = (arm.matrix_world @ arm.pose.bones["Head"].tail)
    HX, HY, HZ = (float(v) for v in os.environ.get("HERO_CAM", "-0.70,-2.25,0.50").split(","))
    cam = camera(sc, (HX, HY, HZ), tuple(R((float(os.environ.get("HERO_AIMX", "0")), 0.0, float(os.environ.get("HERO_AIMZ", "1.22"))))), lens=float(os.environ.get("HERO_LENS", "60")), fstop=2.8, focus=eye)
    MOON_AT = cam.location + (hc + Vector((0.10, 0.0, 0.10)) - cam.location).normalized() * 300
elif SHOT == "back":     # B10: from behind her shoulder, toward the moon
    cam = camera(sc, (0.35, 2.0, 1.45), (-1.6, -6.0, 2.05), lens=40, fstop=2.8, focus=eye)   # she on the left third from the hips up, the moon on the right
print("SHOT", SHOT, "CAM", tuple(round(c, 3) for c in cam.location))

# ---------- v3 acting: the camera is set from the base pose above; ACT changes only her, keyed to narration time ----------
ACT = os.environ.get("ACT", ""); AT = float(os.environ.get("ACT_T", "0"))
def _e(t0, t1):
    x = max(0.0, min(1.0, (AT - t0) / (t1 - t0))); return x * x * (3 - 2 * x)
def _lerp(a, b, u): return Vector(a) * (1 - u) + Vector(b) * u
def _twist(bone, deg):
    from mathutils import Matrix as _M
    pb = arm.pose.bones[bone]; pb.matrix = pb.matrix @ _M.Rotation(math.radians(deg), 4, "Y"); bpy.context.view_layer.update()
def _gaze(x, z):
    for eb in ("LeftEye", "RightEye"):
        pb = arm.pose.bones.get(eb)
        if pb: pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(x * GZ), 0, math.radians(z * GZ))
GZ = 0.35       # v6c: the heroine's eyes are shallow discs: the old rig's gaze angles rolled her irises out of sight
def _shapes(d):
    for k, v in d.items(): shape(body, k, v)
sway = math.sin(2 * math.pi * AT / 3.1)                           # breath and weight shift: she is never frozen
if ACT:
    pose_world(arm, "Spine", (0.012 * sway, 0.02, 1)); pose_world(arm, "Spine2", (0.0, -0.05 + 0.012 * math.sin(2 * math.pi * AT / 3.9), 1))
if ACT == "realise":      # 11.17-15.02: she studies the light in her palm; it answers (12.74); she lifts it and looks up in wonder
    up_hand = _e(12.45, 13.35); look_up = _e(13.30, 14.20); smile = _e(14.0, 14.8)
    pose_world(arm, "RightForeArm", _lerp((0.30, -0.88, 0.36), (0.26, -0.80, 0.62), up_hand), up=(-0.5, 0, 0.85))
    pose_world(arm, "RightHand", _lerp((0.30, -0.95, 0.02), (0.26, -0.90, 0.26), up_hand), up=(-1, 0, 0))
    pose_world(arm, "LeftForeArm", _lerp((0.08, -0.10, -1), (0.22, -0.35, -0.75), look_up)); pose_world(arm, "LeftHand", _lerp((0.05, -0.08, -1), (0.25, -0.4, -0.7), look_up))
    bpy.context.view_layer.update(); palm = (bone_head(arm, "RightHand") + bone_tail(arm, "RightHand")) / 2
    hd = bone_head(arm, "Head"); lk = (palm - hd).normalized()
    h_palm = (lk * 0.33 + Vector((0, 0, 1)) * 0.85).normalized(); h_up = (Vector((0, 0, 1)) * 0.85 + Vector((0.36, 0.93, 0)) * 0.16).normalized()
    pose_world(arm, "Head", _lerp(h_palm, h_up, look_up).normalized())
    _gaze(-14 + 12 * look_up, -9 + 9 * look_up)
    # v4 face: small, believable changes only (no wide stare): relaxed lids, a little brow lift, lips just parted, a soft smile
    _shapes({"browInnerUp": 0.12 + 0.14 * look_up, "eyeWideLeft": 0.05 * look_up, "eyeWideRight": 0.05 * look_up,
             "jawOpen": 0.03 + 0.04 * look_up * (1 - smile), "eyeBlinkLeft": 0.22 - 0.12 * look_up, "eyeBlinkRight": 0.22 - 0.12 * look_up,
             "mouthSmile": 0.10 * look_up + 0.14 * smile})
elif ACT == "check":      # 38.10-41.73: she raises the clock to her face, tilts her head to study it, then knows (40.35)
    raise_ = _e(38.15, 39.30); tilt = _e(39.30, 40.10); know = _e(40.35, 41.10)
    pose_world(arm, "RightForeArm", _lerp((0.30, -0.88, 0.36), (0.24, -0.86, 0.44), raise_), up=(-0.5, 0, 0.85))   # v6: her arm is shorter, keep the clock under her chin
    pose_world(arm, "RightHand", _lerp((0.30, -0.95, 0.02), (0.24, -0.92, 0.22), raise_), up=(-1, 0, 0))
    bpy.context.view_layer.update(); palm = (bone_head(arm, "RightHand") + bone_tail(arm, "RightHand")) / 2
    hd = bone_head(arm, "Head"); lk = (palm + Vector((-0.06, -0.05, 0.11)) - hd).normalized()
    pose_world(arm, "Head", (lk * (0.33 + 0.12 * tilt) + Vector((0, 0, 1)) * 0.85).normalized())
    _twist("Head", 0.0); hb = arm.pose.bones["Head"]
    from mathutils import Matrix as _M
    hb.matrix = hb.matrix @ _M.Rotation(math.radians(11 * tilt - 6 * know), 4, "Z"); bpy.context.view_layer.update()   # the curious head tilt
    _shapes({"browInnerUp": 0.12 - 0.08 * tilt * (1 - know) + 0.14 * know, "eyeWideLeft": 0.05 * know, "eyeWideRight": 0.05 * know,
             "eyeSquintLeft": 0.0, "eyeSquintRight": 0.0, "eyeBlinkLeft": 0.0, "eyeBlinkRight": 0.0,     # v6c: looking down, any squint closed her eyes
             "mouthSmile": 0.18 * know, "jawOpen": 0.03 + 0.03 * know})
    clock_pos = palm + (Vector((0.0, -0.015, 0.072)) if os.environ.get("CLOCK_ON_PALM", "1") == "1" else Vector((-0.06, -0.05, 0.11)))   # v7c: the clock rests in her palm (it hovered beside it)
    _gaze(float(os.environ.get("CHECK_GX", "0")), float(os.environ.get("CHECK_GZ", "12")))   # v6e: eyes up onto the clock face (looking down, her irises slid under the lids)
    os.environ["CLOCK_STEP"] = str(int(AT * 9))                     # its hands run wrong, all the time
elif ACT == "turn":       # 50.62-54.32: "सोचो" - she turns and looks back over her shoulder, at us
    tu = _e(50.90, 51.95); smile = _e(51.7, 52.5)
    pose_world(arm, "RightArm", (-0.16, 0.04, -1)); pose_world(arm, "RightForeArm", (-0.08, -0.10, -1)); pose_world(arm, "RightHand", (-0.05, -0.08, -1))
    curl_fingers(arm, "Right", 0.35, 0.2)     # v6: both arms at rest (the turn showed the glow hand sticking out at her side)
    for bn, deg in (("Spine1", 16), ("Spine2", 26), ("Neck", 44), ("Head", 62)): _twist(bn, deg * tu)   # v6c: far enough that her eye shows
    _gaze(0, float(os.environ.get("TURN_GAZE", "30")) * tu); _shapes({"mouthSmile": 0.22 * smile, "browInnerUp": 0.10 + 0.08 * tu, "eyeBlinkLeft": 0.15, "eyeBlinkRight": 0.15})
elif ACT == "fly":        # "क्या करोगे?" (56.69): she opens her arms and rises off the lake, toward the moon
    rise = _e(56.55, 58.85); arms = _e(56.40, 57.30)
    arm.location.z += 0.95 * rise ** 1.4
    pose_world(arm, "LeftArm", _lerp((0.16, 0.04, -1), (0.95, 0.05, 0.10), arms)); pose_world(arm, "LeftForeArm", _lerp((0.08, -0.10, -1), (0.95, -0.05, 0.25), arms))
    pose_world(arm, "LeftHand", _lerp((0.05, -0.08, -1), (0.95, 0.0, 0.25), arms))
    pose_world(arm, "RightArm", _lerp((-0.10, -0.42, -0.90), (-0.95, 0.05, 0.10), arms)); pose_world(arm, "RightForeArm", _lerp((0.30, -0.88, 0.36), (-0.95, -0.05, 0.25), arms))
    pose_world(arm, "RightHand", _lerp((0.30, -0.95, 0.02), (-0.95, 0.0, 0.25), arms))
    pose_world(arm, "Head", _lerp((0.0, -0.1, 1), (0.05, 0.25, 1), arms).normalized())
    _shapes({"mouthSmile": 0.22 * arms, "browInnerUp": 0.12 * arms, "eyeBlinkLeft": 0.10, "eyeBlinkRight": 0.10})
    _gaze(float(os.environ.get("FLY_GX", "-14")) * (1 - arms) / GZ + float(os.environ.get("FLY_GX1", "0")) * arms / GZ, -9 * (1 - arms) / GZ)   # v6e: as she looks up, her irises stay in the eye
if ACT:
    bpy.context.view_layer.update()
    palm = (bone_head(arm, "RightHand") + bone_tail(arm, "RightHand")) / 2
    print("ACT", ACT, AT, "PALM", tuple(round(c, 3) for c in palm))
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920

# ---------- dream lake ----------
wm = mat("water", (0.004, 0.006, 0.014), rough=0.025, coat=0.0)
nt = wm.node_tree; P = nt.nodes["Principled BSDF"]
P.inputs["Specular IOR Level"].default_value = 0.65
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.025
tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], P.inputs["Normal"])
plane("lake", (600, 600), (0, 0, WATER_Z), wm)
# ripple rings where her ankles meet the water
ripple = mat("ripple", (0.6, 0.7, 1.0), rough=0.05)
for i, r in enumerate((0.16, 0.24, 0.34)):
    for fx in (-0.1, 0.1):
        t = bpy.data.objects.new(f"rip{i}{fx}", bpy.data.meshes.new("rip")); link(t)
        import bmesh
        b = bmesh.new(); bmesh.ops.create_circle(b, cap_ends=False, segments=96, radius=r); b.to_mesh(t.data); b.free()
        t.location = (fx, -0.02, WATER_Z + 0.001); t.modifiers.new("s", "SKIN")
        for v in t.data.skin_vertices[""].data: v.radius = (0.0025 - i * 0.0006, 0.0008)
        t.data.materials.append(ripple)

# ---------- sky, moon ----------
world_hdri(sc, PH / "hdri" / "kloppenheim_02_puresky_2k.hdr", strength=0.4, rot_z=40, tint=(0.55, 0.45, 1.0), sat=0.8, bg_strength=0.55)
moon_m = emission("moon", MOON, 3.2)
mnt = moon_m.node_tree; em = mnt.nodes["Emission"]
mn = mnt.nodes.new("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = 2.2; mn.inputs["Detail"].default_value = 8
cr = mnt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.55, 0.6, 0.8, 1); cr.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
mnt.links.new(mn.outputs["Fac"], cr.inputs["Fac"]); mnt.links.new(cr.outputs["Color"], em.inputs["Color"])
moon = bpy.data.objects.new("moon", bpy.data.meshes.new("moon")); link(moon)
import bmesh
b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=64, v_segments=32, radius=1.0); b.to_mesh(moon.data); b.free()
moon.location = MOON_AT if MOON_AT is not None else in_view(cam, 0.55, 0.78, 300); moon.scale = (11, 11, 11); moon.data.materials.append(moon_m)
for p in moon.data.polygons: p.use_smooth = True
sun("moonlight", tuple(cam.location - moon.location), 0.9, MOON, angle=1.2)

# ---------- floating fragments of her bedroom (out of focus behind her) ----------
wood = pbr("frame_wood", "wood_floor_worn", scale=0.5, val=0.6)
def window_frame(loc, rot, s=1.0):
    e = bpy.data.objects.new("window", None); link(e); e.location = loc; e.rotation_euler = rot; e.scale = (s, s, s)
    parts = [((1.1, 0.08, 0.08), (0, 0, 0.8)), ((1.1, 0.08, 0.08), (0, 0, -0.8)), ((0.08, 0.08, 1.68), (-0.55, 0, 0)), ((0.08, 0.08, 1.68), (0.55, 0, 0)),
             ((0.04, 0.05, 1.6), (0, 0, 0)), ((1.06, 0.05, 0.04), (0, 0, 0.1))]
    for sz, lc in parts:
        o = box("wf", sz, lc, wood, bevel=0.006); o.parent = e
    cm = mat("sheer", (0.85, 0.85, 0.92), rough=0.8, transmission=0.0, alpha=1.0)
    cm.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.0
    tr = cm.node_tree.nodes.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (0.8, 0.82, 0.95, 1)
    tp = cm.node_tree.nodes.new("ShaderNodeBsdfTransparent"); mx1 = cm.node_tree.nodes.new("ShaderNodeMixShader"); mx2 = cm.node_tree.nodes.new("ShaderNodeMixShader")
    mx1.inputs[0].default_value = 0.5; mx2.inputs[0].default_value = 0.55
    L = cm.node_tree.links; L.new(cm.node_tree.nodes["Principled BSDF"].outputs[0], mx1.inputs[1]); L.new(tr.outputs[0], mx1.inputs[2])
    L.new(mx1.outputs[0], mx2.inputs[1]); L.new(tp.outputs[0], mx2.inputs[2]); L.new(mx2.outputs[0], cm.node_tree.nodes["Material Output"].inputs[0])
    c = plane("curtain", (0.7, 1.9), (0.2, -0.12, -0.1), cm, rot=(math.radians(90), 0, 0), subdiv=60); c.parent = e
    d = c.modifiers.new("folds", "DISPLACE"); tx = bpy.data.textures.new("folds", "WOOD"); tx.wood_type = "BANDNOISE"; tx.noise_scale = 0.12; tx.turbulence = 4
    d.texture = tx; d.strength = 0.06; d.direction = "Z"; d.texture_coords = "LOCAL"
    c.modifiers.new("sub", "SUBSURF").levels = 1
    return e
window_frame(tuple(in_view(cam, *((0.93, 0.95) if SHOT == "hero" else (0.52, 0.72)), 10.5)), (math.radians(8), math.radians(-12), math.radians(-12)), 1.15)
LANT = in_view(cam, -0.78, 0.74, 5.2)
lan, _ = model("brass_diya_lantern", loc=tuple(LANT), rot=(math.radians(12), math.radians(-8), 0), scale=1.4)
point("lantern_glow", tuple(LANT + Vector((0, 0, 0.23))), 4.0, AMBER, radius=0.03)
# a few books, suspended and turning
bk, objs = model("decorative_book_set_01", loc=(0, 0, 0))
books = [o for o in objs if o.type == "MESH"]
random.shuffle(books)
for o, (lc, rt) in zip(books[:3], [((0.55, 1.6, 2.35), (20, 35, 60)), ((-0.35, 4.6, 2.9), (-30, 10, 120)), ((2.2, 2.2, 1.45), (60, -25, 10))]):
    o.parent = None; o.location = lc; o.rotation_euler = tuple(math.radians(a) for a in rt)
for o in books[3:]: o.hide_render = True

# v7c: the long hair is rigid (its spring bones only move in a VRM runtime), so a tilted head swung it out as one stiff sheet.
# Let gravity pull every hair segment below the root toward hanging straight down.
_hang = float(os.environ.get("HAIR_HANG", "0"))
if _hang > 0:
    for _b in sorted([b for b in arm.pose.bones if b.name.startswith("J_Sec_Hair") and not b.name.endswith("_end") and not b.name.startswith("J_Sec_Hair1_")],
                     key=lambda b: (b.name.split("_")[-1], b.name)):
        if not _b.children or ("J_Sec_Hair3_" + _b.name.split("_")[-1]) not in arm.pose.bones: continue   # long hair only (the short chains are her fringe)
        _mw = arm.matrix_world; _h = _mw @ _b.head; _d = ((_mw @ _b.children[0].head) - _h).normalized()   # the hair's real direction (bone tails do not follow it)
        _q = _d.rotation_difference((_d * (1 - _hang) + Vector((0, float(os.environ.get("HAIR_BACK", "0.4")), -1)).normalized() * _hang).normalized())
        from mathutils import Matrix as _MM
        _b.matrix = _mw.inverted() @ (_MM.Translation(_h) @ _q.to_matrix().to_4x4() @ _MM.Translation(-_h)) @ _mw @ _b.matrix
        bpy.context.view_layer.update()
# ---------- B08: the clock whose hands run wrong ----------
if SHOT == "clock":
    from mathutils import Quaternion
    croot, cobjs = model("alarm_clock_01", loc=(0, 0, 0))
    want = ((eye - clock_pos).normalized() * 0.35 + (cam.location - clock_pos).normalized() * 0.65 + Vector((0, 0, 0.15))).normalized()
    croot.rotation_mode = "QUATERNION"      # the dial faces -Y in the model (measured)
    croot.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(want)
    croot.location = tuple(clock_pos - croot.rotation_quaternion @ Vector((0, 0, 0.0646))); croot.scale = (1.0, 1.0, 1.0)
    clear = mat("clock_glass", (1, 1, 1), rough=0.03, alpha=0.08)
    for o in cobjs:
        if o.type == "MESH":
            for sl in o.material_slots:
                if sl.material and "Glass" in sl.material.name: sl.material = clear
    step = int(os.environ.get("CLOCK_STEP", "0"))
    spins = {"houd_hand": 47.0, "minute_hand": -131.0, "second_hand": 223.0}   # degrees per step: each hand runs its own way
    for o in cobjs:
        if o.name in spins:
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = Quaternion((0, 1, 0), math.radians(spins[o.name] * step)) @ o.rotation_quaternion
    cg = area("clock_key", tuple(clock_pos + (cam.location - clock_pos).normalized() * 0.35 + Vector((0.12, 0, 0.18))), tuple(clock_pos), 2.5, size=0.25, color=(0.85, 0.9, 1.0))
    cg.visible_camera = False; cg.visible_glossy = False
    lk = bpy.data.collections.new("clock_rx"); [lk.objects.link(o) for o in cobjs if o.type == "MESH"]
    cg.light_linking.receiver_collection = lk          # v6c: it lights the clock only (it blew her face out to white)
    print("CLOCK at", tuple(round(c, 3) for c in clock_pos), "step", step)

# ---------- atmosphere ----------
box("mist", (40, 40, 0.9), (0, 4, WATER_Z + 0.45), volume_mat("mistv", density=0.22, color=(0.75, 0.78, 1.0), anisotropy=0.3, height_falloff=(-0.45, 0.45)))
box("haze", (60, 60, 12), (0, 10, 6), volume_mat("hazev", density=0.0025, color=(0.7, 0.72, 1.0), anisotropy=0.5))
dust = bpy.data.meshes.new("dust"); dv = []
for _ in range(260):
    dv.append((random.uniform(-1.6, 1.6), random.uniform(-0.9, 3.5), random.uniform(0.3, 2.6)))
dust.from_pydata(dv, [], []); dob = link(bpy.data.objects.new("dust", dust))
gn = dob.modifiers.new("inst", "NODES"); tree = bpy.data.node_groups.new("dust", "GeometryNodeTree")
tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi = tree.nodes.new("NodeGroupInput"); go = tree.nodes.new("NodeGroupOutput"); ico = tree.nodes.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.0018
iop = tree.nodes.new("GeometryNodeInstanceOnPoints"); smn = tree.nodes.new("GeometryNodeSetMaterial"); smn.inputs["Material"].default_value = emission("dustm", (0.75, 0.8, 1.0), 2.5)
tree.links.new(gi.outputs[0], iop.inputs["Points"]); tree.links.new(ico.outputs["Mesh"], iop.inputs["Instance"]); tree.links.new(iop.outputs[0], smn.inputs["Geometry"]); tree.links.new(smn.outputs[0], go.inputs[0]); gn.node_group = tree

# ---------- light ----------
rim = area("rim", (1.1, 1.5, 2.3), (0, 0, 1.45), 110 * float(os.environ.get("RIM_SCALE", "0.45" if os.environ.get("ACT") == "turn" else "1")), size=1.2, color=MOON); rim.visible_camera = False   # v6e: in the turn the rim lit her face white
fill = area("fill", (-0.6, -2.2, 1.0), (0, 0, 1.3), 6, size=2.5, color=(0.45, 0.42, 0.8)); fill.visible_camera = False
bounce = area("water_bounce", (0, -0.6, WATER_Z + 0.02), (0, 0, 1.5), 8, size=1.5, color=(0.5, 0.5, 0.9)); bounce.visible_camera = False
palm_glow = point("palm_glow", palm + Vector((0, 0, 0.05)), 0.0 if EYES == "closed" else 1.6, AMBER, radius=0.035)
palm_glow.visible_camera = False; palm_glow.visible_glossy = True


render_setup(sc, opt, exposure=0.0)
LAYER = os.environ.get("LAYER", "")
if LAYER == "bg":       # the world without her (her reflection and shadow stay)
    for o in CHAR_OBJS: o.visible_camera = False
elif LAYER == "fg":     # her alone on a transparent film, still lit and reflected by the world
    for o in bpy.data.objects:
        if o not in CHAR_OBJS and o.type != "CAMERA": o.visible_camera = False
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"
grade(sc, lift=(0.975, 0.97, 1.06), gamma=(1.0, 0.99, 1.03), gain=(1.02, 1.0, 1.0), vignette=0.25, glare=0.3)
render(sc, opt["out"] or ROOT / "lookdev" / "blender_v1" / "S2_character_B03_raw.png")
