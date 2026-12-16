"""S1 · B01 (0.00–4.50 s) · wide establishing shot: a real city-apartment bedroom at about 3:30 am.
Moonlight through a sheer curtain makes volumetric shafts across the bed; the same woman (S2) sleeps on her side
under a cloth-simulated duvet. 35 mm from the doorway, door jamb as soft foreground. Literal.
"""
import bpy, os, math, random, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import *

opt = args(); sc = reset(); random.seed(3)
RX, RY, RH = 1.9, 2.4, 2.75            # half width, half depth, height
MATTRESS_TOP = 0.56

# ---------- room shell ----------
plaster = pbr("plaster", "painted_plaster_wall", scale=0.45, tint=(0.62, 0.66, 0.74), sat=0.3)
ceil_m = pbr("ceiling", "painted_plaster_wall", scale=0.4, tint=(0.75, 0.77, 0.8), sat=0.2)
floor_m = pbr("floor", "wood_floor_worn", scale=0.55, val=0.7, rough_mul=0.8)
box("floor", (2 * RX, 2 * RY, 0.04), (0, 0, -0.02), floor_m)
box("ceiling", (2 * RX, 2 * RY, 0.04), (0, 0, RH + 0.02), ceil_m)
box("wall_back", (2 * RX, 0.12, RH), (0, RY + 0.06, RH / 2), plaster)
box("wall_right", (0.12, 2 * RY, RH), (RX + 0.06, 0, RH / 2), plaster)
box("wall_front", (2 * RX, 0.12, RH), (0, -RY - 0.06, RH / 2), plaster)
# left wall with a window beside the headboard (y 1.25..2.15, z 0.85..2.35)
WY0, WY1, WZ0, WZ1 = 1.25, 2.15, 0.85, 2.35
for sz, lc in [((0.12, RY + WY0, RH), (-RX - 0.06, (-RY + WY0) / 2, RH / 2)), ((0.12, RY - WY1, RH), (-RX - 0.06, (WY1 + RY) / 2, RH / 2)),
               ((0.12, WY1 - WY0, WZ0), (-RX - 0.06, (WY0 + WY1) / 2, WZ0 / 2)), ((0.12, WY1 - WY0, RH - WZ1), (-RX - 0.06, (WY0 + WY1) / 2, (WZ1 + RH) / 2))]:
    box("wall_left", sz, lc, plaster)
skirting = mat("skirting", (0.55, 0.56, 0.58), rough=0.4)
for sz, lc in [((2 * RX, 0.02, 0.09), (0, RY - 0.01, 0.045)), ((0.02, 2 * RY, 0.09), (RX - 0.01, 0, 0.045))]:
    box("skirting", sz, lc, skirting)
frame_wood = pbr("frame_wood", "wood_floor_worn", scale=0.4, val=0.5)
wy, wz = (WY0 + WY1) / 2, (WZ0 + WZ1) / 2
for sz, lc in [((0.16, WY1 - WY0 + 0.1, 0.06), (-RX + 0.02, wy, WZ0 - 0.02)), ((0.16, WY1 - WY0 + 0.1, 0.05), (-RX + 0.02, wy, WZ1 + 0.02)),
               ((0.12, 0.05, WZ1 - WZ0), (-RX + 0.01, WY0 - 0.02, wz)), ((0.12, 0.05, WZ1 - WZ0), (-RX + 0.01, WY1 + 0.02, wz)),
               ((0.06, 0.04, WZ1 - WZ0), (-RX - 0.02, wy, wz)), ((0.06, WY1 - WY0, 0.04), (-RX - 0.02, wy, WZ0 + 0.55))]:
    box("window_frame", sz, lc, frame_wood, bevel=0.005)
box("sill", (0.28, WY1 - WY0 + 0.24, 0.035), (-RX + 0.08, wy, WZ0 - 0.06), mat("sill", (0.6, 0.6, 0.6), rough=0.35))
# window glass (thin, clear) so the night outside reflects faintly
box("pane", (0.006, WY1 - WY0, WZ1 - WZ0), (-RX - 0.03, wy, wz), mat("pane", (1, 1, 1), rough=0.0, transmission=1.0, ior=1.5))

# sheer curtain, half drawn, with real folds
def sheer():
    """A light linen drape: mostly diffuse with a little translucency, so backlight glows through it softly."""
    cm = bpy.data.materials.new("sheer"); cm.use_nodes = True; nt = cm.node_tree; nt.nodes.clear()
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (0.42, 0.45, 0.55, 1)
    df = nt.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (0.5, 0.52, 0.58, 1)
    tp = nt.nodes.new("ShaderNodeBsdfTransparent"); m1 = nt.nodes.new("ShaderNodeMixShader"); m2 = nt.nodes.new("ShaderNodeMixShader")
    m1.inputs[0].default_value = 0.3; m2.inputs[0].default_value = 0.12; o = nt.nodes.new("ShaderNodeOutputMaterial")
    L = nt.links; L.new(df.outputs[0], m1.inputs[1]); L.new(tr.outputs[0], m1.inputs[2]); L.new(m1.outputs[0], m2.inputs[1]); L.new(tp.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], o.inputs[0])
    return cm
cur = plane("curtain", (0.62, 2.45), (-RX + 0.12, WY1 - 0.06, 1.38), sheer(), rot=(math.radians(90), 0, math.radians(90)), subdiv=90)
# even vertical pleats (local x across, local y down the drop), gathered slightly at the rod, freer at the hem
import random; random.seed(7)
phase = [random.uniform(-0.25, 0.25) for _ in range(40)]
for v in cur.data.vertices:
    x, y = v.co.x, v.co.y; t = (y + 1.225) / 2.45            # 0 at the hem, 1 at the rod
    k = (x + 0.31) / 0.115; amp = 0.028 * (0.8 + 0.35 * (1 - t))
    v.co.z = amp * math.sin(2 * math.pi * k + phase[int(k) % 40] * (1 - t))
cur.modifiers.new("sub", "SUBSURF").levels = 1
for p_ in cur.data.polygons: p_.use_smooth = True
box("rod", (0.025, WY1 - WY0 + 0.7, 0.025), (-RX + 0.12, wy, WZ1 + 0.18), mat("rod", (0.12, 0.12, 0.12), rough=0.3, metal=1.0))

# ---------- bed ----------
bed_wood = pbr("bed_wood", "wood_floor_worn", scale=0.35, val=0.35, sat=0.8)
linen_w = pbr("linen_white", "rough_linen", scale=3.4, tint=(0.62, 0.63, 0.64), sat=0.12, bump=0.6)   # fitted cotton sheet
linen_d = pbr("linen_duvet", "rough_linen", scale=2.2, tint=(0.44, 0.46, 0.52), sat=0.2, bump=0.8)
# bed turned 90°: headboard against the left wall, so she sleeps facing the camera; the window is behind, right
BL, BW = 2.1, 1.65                         # length (x), width (y)
BX0, BX1 = -RX + 0.05, -RX + 0.05 + BL     # head end .. foot end
BYC = 0.55                                 # bed centre line (y)
box("bed_frame", (BL, BW + 0.08, 0.26), ((BX0 + BX1) / 2, BYC, 0.2), bed_wood, bevel=0.01)
box("headboard", (0.08, BW + 0.12, 1.05), (BX0 + 0.04, BYC, 0.6), bed_wood, bevel=0.012)
box("headboard_pad", (0.06, BW - 0.1, 0.55), (BX0 + 0.1, BYC, 0.92), pbr("pad", "rough_linen", scale=2, tint=(0.35, 0.37, 0.42), sat=0.3), bevel=0.03)
mattress = box("mattress", (BL - 0.12, BW, 0.24), ((BX0 + BX1) / 2 + 0.04, BYC, MATTRESS_TOP - 0.12), linen_w, bevel=0.06)
# ---------- the sleeper (same character as S2), on her right side, facing the room ----------
from lib_bed import make_pillow, press_pillow, evaluated_points, cotton
arm, body = load_character()
sleepwear(body, color=(0.16, 0.165, 0.18))
arm.rotation_euler = (0, math.radians(-90), 0)                       # head toward the headboard (-X), facing -Y
HEAD_Y = BYC - 0.22
arm.location = (BX0 + 0.40 + 1.5, HEAD_Y, MATTRESS_TOP + 0.165)    # right shoulder rests on the mattress
bpy.context.view_layer.update()
# directions as (forward, headward, up) for a side-sleeper, mapped to the world: forward=-Y, headward=-X, up=+Z
W_ = lambda f, h, u: (-h, -f, u)
def P(bone, f, h, u, up=None): pose_world(arm, bone, W_(f, h, u), up=W_(*up) if up else None)
FRONT = (1, 0, 0)
# spine, neck and head in one line on the pillow, a slight forward curl; the face turned to the room, tipped down
P("Spine", 0.03, 1, 0, FRONT); P("Spine1", 0.08, 1, 0, FRONT); P("Spine2", 0.12, 1, 0, FRONT)
P("Neck", 0.12, 1, 0.02, (1, -0.10, -0.12))
P("Head", 0.08, 1, 0.0, (0.94, -0.12, -0.30))
P("RightUpLeg", 0.72, -0.69, -0.04); P("RightLeg", -0.42, -0.90, -0.03); P("RightFoot", 0.35, -0.5, -0.1)     # lower leg
P("LeftUpLeg", 0.82, -0.55, -0.16); P("LeftLeg", -0.36, -0.92, -0.12); P("LeftFoot", 0.35, -0.5, -0.1)        # upper leg
P("RightArm", 0.45, 0.30, -0.14); P("RightForeArm", 0.02, 0.99, 0.04); P("RightHand", 0.0, 0.99, -0.02)   # v6: the lower hand tucked under the pillow (her shorter arm left it lying in front of her face)     # lower arm forward, hand by her waist
P("LeftArm", 0.30, -0.88, -0.37); P("LeftForeArm", 0.55, -0.62, -0.56); P("LeftHand", 0.6, -0.5, -0.62)        # upper arm along her side
curl_fingers(arm, "Right", 0.45, 0.3); curl_fingers(arm, "Left", 0.5, 0.3)
EYE_OPEN = float(os.environ.get("EYE_OPEN", "0"))     # v6: 0 asleep .. 1 eyes open ("होश में आ सकते हो?")
_wd = 0.25 * max(0.0, EYE_OPEN - 0.7) / 0.3
_far = 1.0 if os.environ.get("SHOT", "wide") == "eye" else 1.0 - 0.40 * EYE_OPEN   # the eye pressed into the pillow: shut in the ECU, half open in the close-up
for k_, v_ in {"eyeBlinkLeft": 1.0 - EYE_OPEN, "eyeBlinkRight": _far, "jawOpen": 0.02, "browInnerUp": 0.10 * EYE_OPEN, "mouthClose": 0.15,
               "eyeWideLeft": _wd, "eyeWideRight": _wd}.items(): shape(body, k_, v_)
bpy.context.view_layer.update()
face = (bone_head(arm, "LeftEye") + bone_head(arm, "RightEye")) / 2
headc = bone_head(arm, "Head")
print("FACE", tuple(round(c, 3) for c in face), "HEAD", tuple(round(c, 3) for c in headc))
for _b in ("RightHand", "LeftHand", "RightForeArm", "LeftForeArm", "RightArm", "LeftArm"): print("BONE", _b, tuple(round(c, 3) for c in bone_head(arm, _b)), tuple(round(c, 3) for c in bone_tail(arm, _b)))

# ---------- pillows: sewn cotton, the front one takes her head's weight ----------
case = cotton("pillowcase", (0.70, 0.70, 0.68), pbr, scale=3.4)
piping = cotton("piping", (0.62, 0.62, 0.60), pbr, scale=6)
PH_ = 0.15
p_front = make_pillow("pillow0", 0.50, 0.70, PH_, (headc.x + 0.03, headc.y + 0.06, MATTRESS_TOP + 0.42 * PH_), 93, case, piping)
p_back = make_pillow("pillow1", 0.50, 0.70, 0.17, (BX0 + 0.33, BYC + 0.40, MATTRESS_TOP + 0.42 * 0.17), 86, case, piping)
p_back.rotation_euler = (0, math.radians(-14), math.radians(86)); p_back.location.z += 0.05     # leaning on the headboard
for o in (p_front, p_back): o.modifiers["sub"].show_viewport = False
bpy.context.view_layer.update()
press_pillow(p_front, evaluated_points([body]), floor=MATTRESS_TOP + 0.025)
for o in (p_front, p_back): o.modifiers["sub"].show_viewport = True

# ---------- duvet: cloth simulation falling onto the sleeper and mattress ----------
DUV_TOP = max(BX1 - 1.70, bone_head(arm, "Neck").x + float(os.environ.get("DUV_GAP", "-0.04")))   # v6: the edge follows her neck (the new heroine is shorter)
duv = plane("duvet", (BX1 - DUV_TOP, BW + 0.55), ((BX1 + DUV_TOP) / 2, BYC, 0.95), linen_d, subdiv=96)   # top edge at her neck: covers shoulder and arm
print("DUVET top", round(DUV_TOP, 3), "old", round(BX1 - 1.70, 3))
cl = duv.modifiers.new("cloth", "CLOTH"); s = cl.settings
s.quality = 7; s.mass = 0.6; s.tension_stiffness = 14; s.compression_stiffness = 14; s.shear_stiffness = 6; s.bending_stiffness = 1.2
s.air_damping = 2.0; cl.collision_settings.distance_min = 0.006; cl.collision_settings.use_self_collision = False
for ob in (body, mattress, bpy.data.objects["bed_frame"], p_front, p_back):
    c = ob.modifiers.new("collision", "COLLISION"); ob.collision.thickness_outer = 0.012; ob.collision.cloth_friction = 8
sc.frame_start = 1; sc.frame_end = 60; cl.point_cache.frame_end = 60
for f in range(1, 61):
    sc.frame_set(f)
print("CLOTH settled at frame", sc.frame_current)
# freeze the settled duvet and bind it to her body, so it rises and falls with her breathing
with bpy.context.temp_override(object=duv, active_object=duv, selected_objects=[duv]):
    bpy.ops.object.modifier_apply(modifier="cloth")
sdm = duv.modifiers.new("follow", "SURFACE_DEFORM"); sdm.target = body; sdm.falloff = 6
with bpy.context.temp_override(object=duv, active_object=duv, selected_objects=[duv]):
    bpy.ops.object.surfacedeform_bind(modifier="follow")
sd = duv.modifiers.new("solid", "SOLIDIFY"); sd.thickness = 0.035; sd.offset = 1
duv.modifiers.new("sub", "SUBSURF").levels = 2
for p in duv.data.polygons: p.use_smooth = True
BREATH = float(os.environ.get("BREATH", "0"))      # 0 = end of exhale, 1 = top of a calm inhale
if BREATH:
    for bn, sx, sy, sz in (("Spine2", 0.018, 0.008, 0.032), ("Spine1", 0.012, 0.004, 0.022), ("Spine", 0.004, 0.0, 0.010)):
        pb = arm.pose.bones[bn]; pb.scale = (1 + sx * BREATH, 1 + sy * BREATH, 1 + sz * BREATH)
    bpy.context.view_layer.update()
print("BREATH", BREATH)

# ---------- furniture and props ----------
NSX = BX0 + 0.28; NSY = BYC - BW / 2 - 0.34
ns, _ = model("painted_wooden_nightstand", loc=(NSX, NSY, 0), rot=(0, 0, math.radians(90)))
NS_TOP = 0.616
lamp, _ = model("brass_diya_lantern", loc=(NSX - 0.1, NSY + 0.1, NS_TOP), scale=1.0)   # switched off
clock, _ = model("alarm_clock_01", loc=(NSX + 0.12, NSY - 0.12, NS_TOP), rot=(0, 0, math.radians(30)))
cylinder("water_glass", 0.034, 0.105, (NSX - 0.06, NSY - 0.06, NS_TOP + 0.0525), mat("glass", (1, 1, 1), rough=0.02, transmission=1.0, ior=1.5), verts=64, cap=True)
cylinder("water", 0.031, 0.07, (NSX - 0.06, NSY - 0.06, NS_TOP + 0.04), mat("water_in", (0.9, 0.95, 1.0), rough=0.0, transmission=1.0, ior=1.33), verts=64)
ph = box("phone", (0.075, 0.155, 0.008), (NSX + 0.11, NSY + 0.1, NS_TOP + 0.004), mat("phone", (0.02, 0.02, 0.025), rough=0.25), bevel=0.004, rot=(0, 0, math.radians(-12)))
cylinder("standby_led", 0.0018, 0.001, (NSX + 0.15, NSY + 0.15, NS_TOP + 0.009), emission("led", AMBER, 40), verts=12)
plant, _ = model("potted_plant_01", loc=(-RX + 0.35, RY - 0.3, 0), scale=0.95)
bk, objs = model("decorative_book_set_01", loc=(0, 0, 0))
books = [o for o in objs if o.type == "MESH"]
for i, o in enumerate(books):
    if i < 2:
        o.parent = None; o.location = (NSX + 0.02, NSY + 0.02, NS_TOP + 0.015 + 0.035 * i); o.rotation_euler = (0, math.radians(90), math.radians(84 + 9 * i))
    else: o.hide_render = True
# chair with a folded cardigan in the corner by the window, a framed print on the back wall
chair = model("WoodenChair_01", loc=(RX - 0.55, RY - 0.6, 0), rot=(0, 0, math.radians(200))) if (PH / "models" / "WoodenChair_01").exists() else None
art = box("print_frame", (0.62, 0.025, 0.82), (-0.2, RY - 0.02, 1.62), mat("frame_black", (0.02, 0.02, 0.02), rough=0.4), bevel=0.004)
box("print_paper", (0.52, 0.01, 0.72), (-0.2, RY - 0.035, 1.62), mat("paper", (0.55, 0.57, 0.6), rough=0.9))
# door jamb: soft foreground occlusion on the left of frame

# ---------- light: moon through the window, faint city glow, nothing warm but the standby LED ----------
world_hdri(sc, PH / "hdri" / "rogland_moonlit_night_2k.hdr", strength=0.35, rot_z=20, tint=(0.82, 0.86, 0.95), sat=0.6, bg_strength=0.6)
moon = sun("moon", (0.58, -0.55, -0.60), 7.5, (0.72, 0.78, 0.94), angle=0.5)   # moonlight: cool but not saturated   # from the window behind her, across the bed toward camera
sky_fill = area("window_sky", (-RX - 0.25, wy, wz), tuple(face), 45, size=1.0, size_y=1.4, color=(0.62, 0.68, 0.88), spread=70)
sky_fill.visible_camera = False; sky_fill.visible_transmission = False; sky_fill.visible_glossy = False
# the room's only other light: a faint neutral spill from the hallway door, low and to the side, so the face has shape
spill = area("door_spill", (face.x + 1.9, face.y - 2.1, face.z + 0.55), tuple(face), 7, size=0.9, size_y=1.8, color=(0.78, 0.8, 0.9), spread=50)
spill.visible_camera = False; spill.visible_glossy = False
haze = box("room_haze", (2 * RX - 0.05, 2 * RY - 0.05, RH - 0.05), (0, 0, RH / 2), volume_mat("room_hazev", density=0.04, color=(0.85, 0.9, 1.0), anisotropy=0.55))

# ---------- camera: 35 mm from the doorway, slight high angle, focus on her face ----------
SHOT = os.environ.get("SHOT", "wide")
LAMP = os.environ.get("LAMP", "off")
if LAMP == "on":   # MILD beat: the diya on the nightstand is lit (warm, the waking world)
    lp = Vector((NSX - 0.1, NSY + 0.1, NS_TOP + 0.13))
    point("diya_flame", tuple(lp), 9, AMBER, radius=0.012)
    point("diya_spill", tuple(lp + Vector((0.05, 0.25, 0.25))), 4, (1.0, 0.62, 0.32), radius=0.15).visible_camera = False
    cylinder("flame", 0.006, 0.022, tuple(lp + Vector((0, 0, -0.01))), emission("flame_m", (1.0, 0.6, 0.25), 60), verts=16)
leye = bone_head(arm, "LeftEye"); reye = bone_head(arm, "RightEye")
top_eye = leye if leye.z > reye.z else reye     # the upper eye, nearer the camera side
if SHOT == "wide":       # 28 mm from the foot corner, high: the bed fills the lower half, the window and curtain above her
    cam = camera(sc, (0.70, -1.55, 1.75), (-1.25, 0.45, 0.70), lens=28, fstop=4.0, focus=face)
elif SHOT == "face":     # 85 mm close-up at about 1.1 m: face on the upper third, the duvet line below
    cam = camera(sc, tuple(face + Vector((0.30, -0.95, 0.58))), tuple(face + Vector((0.05, 0.0, -0.09))), lens=85, fstop=2.8, focus=face)
elif SHOT == "eye":      # 100 mm profile ECU at about 0.55 m, level horizon: her closed eyes and brow on the pillow
    _eo = Vector(tuple(float(v) for v in os.environ.get("EYE_CAM", "0.30,-0.80,0.40").split(",")))     # v7: a natural close-up of her head on the pillow (was a giant-eye macro)
    _et = Vector(tuple(float(v) for v in os.environ.get("EYE_AIM", "0.03,0.04,-0.09").split(",")))
    cam = camera(sc, tuple(top_eye + _eo), tuple(top_eye + _et), lens=float(os.environ.get("EYE_LENS", "65")), fstop=float(os.environ.get("EYE_FSTOP", "5.6")), focus=top_eye)
    if os.environ.get("EYE_BEAM", "55") != "0":   # v6g: a pool of moonlight from the window across her eyes; the rest of the room falls darker
        _bp = Vector(tuple(float(v) for v in os.environ.get("EYE_BEAM_POS", "0.25,-0.7,0.9").split(",")))
        spot("eye_beam", tuple(top_eye + _bp), tuple(top_eye), float(os.environ.get("EYE_BEAM", "55")), angle=float(os.environ.get("EYE_BEAM_ANG", "16")), blend=0.85, color=(0.62, 0.72, 1.0), radius=0.02)
        sky_fill.data.energy *= float(os.environ.get("EYE_FILL", "0.35")); spill.data.energy *= float(os.environ.get("EYE_FILL", "0.35"))
    from mathutils import Matrix
    bpy.context.view_layer.update()
    cam.matrix_world = cam.matrix_world @ Matrix.Rotation(math.radians(float(os.environ.get("ROLL", "0"))), 4, "Z")
elif SHOT == "mild":     # low over the nightstand: the diya in the foreground, her face beyond
    lp = Vector((NSX - 0.1, NSY + 0.1, NS_TOP + 0.12))
    cam = camera(sc, tuple(lp + Vector((0.10, -0.55, 0.07))), tuple((lp * 0.45 + face * 0.55)), lens=40, fstop=2.4, focus=face)
    clock.hide_render = True
    for o in books: o.hide_render = True
    for n_ in ("water_glass", "water"): bpy.data.objects[n_].hide_render = True
    for o in clock.children_recursive: o.hide_render = True
elif SHOT == "glass":    # v3 opening: the moon seen only as a reflection in the water glass on her nightstand, her face beyond
    fill = float(os.environ.get("GLASS_FILL", "0.075"))                                         # water height in the glass
    wobj = bpy.data.objects["water"]; wobj.scale.z = (fill - 0.005) / 0.07; wobj.location.z = NS_TOP + 0.005 + (fill - 0.005) / 2
    P = Vector((NSX - 0.06, NSY - 0.06, NS_TOP + fill))                                        # centre of the water surface
    off = Vector(tuple(float(v) for v in os.environ.get("GLASS_CAM", "0.0,-0.24,0.075").split(",")))
    cam_loc = P + off
    aim = P + (face - P) * float(os.environ.get("GLASS_AIM", "0.3")) + Vector((0, 0, 0.02))
    focus_on = P if os.environ.get("FOCUS", "glass") == "glass" else face
    cam = camera(sc, tuple(cam_loc), tuple(aim), lens=float(os.environ.get("GLASS_LENS", "24")),
                 fstop=float(os.environ.get("FSTOP", "2.0")), focus=tuple(focus_on))
    # the moon in the water: a disc seen only by reflections, on the mirror ray of the camera off the water surface
    inc = (P - cam_loc).normalized(); rv = Vector((inc.x, inc.y, -inc.z))
    if float(os.environ.get("MOON_E", "0")) > 0:
      mm = emission("glass_moon", (0.92, 0.94, 1.0), float(os.environ.get("MOON_E", "12")))
      md = bpy.data.objects.new("glass_moon", bpy.data.meshes.new("gm")); link(md)
      import bmesh
      bm_ = bmesh.new(); bmesh.ops.create_circle(bm_, cap_ends=True, segments=64, radius=float(os.environ.get("MOON_R", "0.05"))); bm_.to_mesh(md.data); bm_.free()
      md.location = P + rv * float(os.environ.get("MOON_D", "2.6")); md.rotation_mode = "QUATERNION"; md.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(-rv)
      md.data.materials.append(mm)
      md.visible_camera = False; md.visible_diffuse = False; md.visible_shadow = False; md.visible_transmission = False; md.visible_volume_scatter = False
    bpy.data.objects["standby_led"].hide_render = True
    for o in [clock, lamp, ph] + books + list(clock.children_recursive) + list(lamp.children_recursive): o.hide_render = True
    print("GLASS P", tuple(round(c, 3) for c in P), "CAM", tuple(round(c, 3) for c in cam_loc), "FACE", tuple(round(c, 3) for c in face))
print("TOPEYE", tuple(round(c, 4) for c in top_eye))
print("SHOT", SHOT, "LAMP", LAMP, "CAM", tuple(round(c, 3) for c in cam.location))

sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
jp = in_view(cam, 1.0, 0.0, 0.8)     # door jamb: soft foreground on the right edge
if SHOT == "wide": box("door_jamb", (0.045, 0.06, 2.3), (jp.x, jp.y, 1.15), pbr("jamb", "wood_floor_worn", scale=0.4, val=0.45))
XRAY = os.environ.get("XRAY") == "1"
if XRAY:   # v3: the same brain as s4_brain_v3, inside her head, alone on a transparent film (composited through her skin)
    from lib_brain import build_brain
    from mathutils import Matrix
    for o in bpy.data.objects:
        if o.type not in ("CAMERA",): o.hide_render = True
    hb = arm.pose.bones["Head"]; hm = arm.matrix_world @ hb.matrix
    hh = hm.translation.copy(); up = (arm.matrix_world @ hb.tail - hh).normalized()
    fw = (face - hh); fw = (fw - up * fw.dot(up)).normalized(); rt = fw.cross(up)
    ctr = hh + up * ((face - hh).dot(up) + float(os.environ.get("XR_UP", "0.035"))) + fw * ((face - hh).dot(fw) - float(os.environ.get("XR_BACK", "0.075")))
    build_brain(ctr, Matrix((rt, fw, up)).transposed(), float(os.environ.get("XR_SIZE", "0.165")), n_nodes=0,
                node_r=0.0055 * 0.103, link_r=0.0011 * 0.103, shell_strength=2.0)
    print("XRAY centre", tuple(round(c, 3) for c in ctr))
    print("XRAY basis", [tuple(round(c, 4) for c in v) for v in (rt, fw, up)], "size", os.environ.get("XR_SIZE", "0.165"))
render_setup(sc, opt, exposure={"wide": 0.9, "face": 0.2, "eye": -0.2, "mild": 0.5, "glass": 0.4}[SHOT])
if XRAY:
    sc.render.film_transparent = True; sc.use_nodes = False; sc.world = bpy.data.worlds.new("black"); sc.world.color = (0, 0, 0)
    sc.render.image_settings.color_mode = "RGBA"
else:
    grade(sc, lift=(0.98, 0.98, 1.01), gamma=(1.0, 1.0, 1.01), gain=(1.0, 1.0, 1.0), vignette=0.25, glare=0.25)
render(sc, opt["out"] or ROOT / "lookdev" / "blender_v1" / "S1_environment_B01_v2_raw.png")
