"""S5 · B05 (18.32–26.36 s) · "in 2020 a study with 355 people tested techniques such as MILD and SSILD".
Exactly 355 figures (counted by the script) stand on a dark floor under one soft top light. They are one group:
the shot does not split them into technique groups, because the plate makes no claim about how the study
assigned people. Matte, slightly varied figures: a data image, not a crowd of clones in sleepwear.
"""
import bpy, os, math, random, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import *

opt = args(); sc = reset(); random.seed(355)
N = 355

# ---------- one posed figure, baked to a static mesh and instanced N times ----------
arm, body = load_character()
bpy.context.view_layer.update()
for side, sx in (("Left", 1), ("Right", -1)):
    pose_world(arm, f"{side}Arm", (0.16 * sx, 0.04, -1)); pose_world(arm, f"{side}ForeArm", (0.08 * sx, -0.1, -1)); pose_world(arm, f"{side}Hand", (0.05 * sx, -0.08, -1))
    curl_fingers(arm, side, 0.35, 0.2)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
fig_me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
fig_me.transform(body.matrix_world)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
fig_me.materials.clear()

# matte figure material with a per-instance tint (object colour), cool and quiet; a few warmer ones for life
fm = bpy.data.materials.new("figure"); fm.use_nodes = True; nt = fm.node_tree; P = nt.nodes["Principled BSDF"]
oi = nt.nodes.new("ShaderNodeObjectInfo"); nt.links.new(oi.outputs["Color"], P.inputs["Base Color"])
P.inputs["Roughness"].default_value = 0.55; P.inputs["Subsurface Weight"].default_value = 0.08
P.inputs["Coat Weight"].default_value = 0.15
fig_me.materials.append(fm)
for p in fig_me.polygons: p.use_smooth = True

# positions: a loose hexagonal field, trimmed to exactly N, gently jittered
pts = []
cols, rows, sp = 19, 26, 0.6
for r in range(rows):
    for c in range(cols):
        x = (c - (cols - 1) / 2) * sp + (sp / 2 if r % 2 else 0); y = r * sp * 0.87
        pts.append((x + random.uniform(-0.13, 0.13), y + random.uniform(-0.1, 0.1)))
pts.sort(key=lambda p: (p[0] / 0.7) ** 2 + ((p[1] - rows * sp * 0.87 / 2) / 1.0) ** 2)   # keep the most central: an oval field
pts = pts[:N]
figs = []
for i, (x, y) in enumerate(pts):
    o = link(bpy.data.objects.new(f"fig{i:03d}", fig_me))
    o.location = (x, y, 0); o.rotation_euler = (0, 0, math.radians(random.uniform(-35, 35)))
    s = random.uniform(0.9, 1.08); o.scale = (s, s, s)
    v = random.uniform(0.28, 0.46); warm = random.random() < 0.12
    o.color = (v * 1.02, v * 0.98, v * 1.12, 1) if not warm else (v * 1.15, v * 0.98, v * 0.9, 1)
    figs.append(o); print("FIG", i, round(x, 4), round(y, 4), round(s, 4))
assert len(figs) == N
print("FIGURES", len(figs))

# ---------- floor, light, air ----------
floor_m = pbr("floor", "concrete_floor", scale=3.0, val=0.22, sat=0.4, rough_mul=0.55)
plane("floor", (60, 60), (0, 4, 0), floor_m)
world_color(sc, (0.004, 0.005, 0.014), 1.0)
cy = rows * sp * 0.87 / 2
key = area("top", (0, cy - 1.0, 9.0), (0, cy, 0), 1400, size=6, size_y=4, color=(0.78, 0.84, 1.0)); key.visible_camera = False
rim = area("rim", (0, cy + 9, 3.0), (0, cy, 1.0), 900, size=10, size_y=1.5, color=(0.45, 0.5, 1.0)); rim.visible_camera = False
box("haze", (30, 16, 8), (0, cy - 2, 4), volume_mat("hazev", density=0.012, color=(0.75, 0.8, 1.0), anisotropy=0.6))

# ---------- camera: high and in front, the whole field in frame ----------
if os.environ.get("CROWD_TOP") == "1":   # v3: straight down on the field, so the 355 read as a dataset
    cam = camera(sc, (0.0, cy - 0.35, 17.0), (0.0, cy, 0.0), lens=float(os.environ.get("CROWD_LENS", "40")), fstop=11.0, focus=(0, cy, 1.6))
else:
    cam = camera(sc, (0.0, -6.2, 8.8), (0.0, cy - 0.2, 0.2), lens=28, fstop=8.0, focus=(0, cy, 0.9))
bpy.context.view_layer.update()
render_setup(sc, opt, exposure=0.1)
grade(sc, lift=(0.98, 0.98, 1.04), gain=(1.0, 1.0, 1.0), vignette=0.25, glare=0.2)
render(sc, opt["out"] or ROOT / "film" / "plates" / "crowd_test.png")
