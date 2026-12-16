"""S3 · B06 (26.36–33.04 s) · 5.3% -> 15.8% shown as two glass cylinders whose fill heights are exactly proportional.
Library template 23 (bar chart rise) adapted to physical lab glassware. Literal.
"""
import bpy, os, math, random, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import *

opt = args(); sc = reset(); random.seed(11)
VAL_A, VAL_B = 5.3, 15.8
FILL_B = 0.42                              # metres of liquid for 15.8
FILL_A = FILL_B * VAL_A / VAL_B            # exact proportion -> 0.14089 m
BENCH_Z = 0.92
print(f"FILL A={FILL_A:.5f} m  B={FILL_B:.5f} m  ratio={FILL_B/FILL_A:.4f} (data ratio {VAL_B/VAL_A:.4f})")

# ---------- room ----------
slate = pbr("slate", "slate_floor_02", scale=0.9, val=0.1, sat=0.4, rough_mul=0.4)
concrete = pbr("concrete", "concrete_floor", scale=0.6, val=0.22, sat=0.4)
box("bench_top", (2.6, 0.9, 0.05), (0, 0.15, BENCH_Z - 0.025), slate, bevel=0.004)
box("bench_body", (2.5, 0.8, 0.9), (0, 0.2, 0.45), mat("cabinet", (0.02, 0.022, 0.026), 0.6))
box("floor", (12, 12, 0.02), (0, 0, -0.01), concrete)
box("back_wall", (12, 0.1, 6), (0, 3.6, 3), concrete)
# background shelving with real lab props, far and out of focus
# background shelving, built to real size (the Poly Haven shelf asset is a multi-piece kit, not one unit)
glass = mat("glass", (0.95, 0.97, 1.0), rough=0.02, transmission=1.0, ior=1.47)
SHELVES = []
metal = mat("shelf_metal", (0.05, 0.055, 0.06), rough=0.6, metal=0.8)
for sx in (-1.15, 0.55):
    for ux in (0, 0.98):
        for uy in (0, 0.38):
            SHELVES.append(box("upright", (0.03, 0.03, 2.0), (sx + ux, 3.2 + uy, 1.0), metal))
    for z in (0.15, 0.6, 1.05, 1.5, 1.95):
        SHELVES.append(box("plank", (1.01, 0.41, 0.025), (sx + 0.49, 3.39, z), metal, bevel=0.004))
_, objs = model("chemistry_set", loc=(-0.66, 3.32, 1.063), scale=0.8); SHELVES += [o for o in objs if o.type == "MESH"]
_, objs = model("binder_notebook", loc=(1.0, 3.35, 0.613), rot=(math.radians(90), 0, 0)); SHELVES += [o for o in objs if o.type == "MESH"]
_, objs = model("vintage_microscope", loc=(0.8, 3.35, 1.513)); SHELVES += [o for o in objs if o.type == "MESH"]
for i in range(9):  # sample jars on the shelves
    SHELVES.append(cylinder(f"jar{i}", 0.035 + 0.01 * (i % 3), 0.12 + 0.04 * (i % 2), (-1.05 + i * 0.27, 3.33, 0.613 + 0.06 + (0.9 if i % 4 == 0 else 0)), glass, verts=32))
model("chemistry_set", loc=(-0.55, 0.42, BENCH_Z), rot=(0, 0, math.radians(20)))
model("industrial_microscope", loc=(0.62, 0.55, BENCH_Z), rot=(0, 0, math.radians(-30)))
for i, (x, z, c) in enumerate([(-1.6, 1.42, (0.2, 1.0, 0.5)), (-0.9, 0.62, (1.0, 0.25, 0.1)), (0.95, 1.05, CYAN), (1.3, 1.8, (0.2, 1.0, 0.5))]):
    s = cylinder(f"led{i}", 0.006, 0.004, (x, 3.0, z), emission(f"ledm{i}", c, 25), verts=12)

# ---------- glassware ----------
frost = mat("etched", (0.85, 0.9, 0.95), rough=0.35, transmission=0.6, ior=1.47)
R_OUT, WALL, H = 0.062, 0.004, 0.60

def graduated_cylinder(x, fill, glow_col, glow_strength, particles, surface_col):
    base_z = BENCH_Z
    # foot
    foot = cylinder(f"foot{x}", 0.09, 0.014, (x, 0, base_z + 0.007), glass, verts=96); foot.modifiers.new("b", "BEVEL").width = 0.003
    # tube with real wall thickness, open top
    tube = cylinder(f"tube{x}", R_OUT, H, (x, 0, base_z + 0.014 + H / 2), glass, verts=128, cap=False)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(tube.data)
    bot = [e for e in bm.edges if all(v.co.z < -H / 2 + 1e-4 for v in e.verts)]
    bmesh.ops.edgeloop_fill(bm, edges=bot); bm.to_mesh(tube.data); bm.free()
    so = tube.modifiers.new("wall", "SOLIDIFY"); so.thickness = WALL; so.offset = -1
    tube.modifiers.new("sub", "SUBSURF").levels = 1
    # graduation marks: etched ticks every 1 cm, longer every 5 cm, on the camera-facing side
    inner_floor = base_z + 0.014 + WALL
    for i in range(1, 55):
        z = inner_floor + i * 0.01
        long = i % 5 == 0
        w = 0.028 if long else 0.014
        t = box(f"tick{x}_{i}", (w, 0.0012, 0.0011 if not long else 0.0016), (x - 0.012, -R_OUT - 0.0002, z), frost)
    # liquid: clear water body + suspended luminous particles + glowing surface line
    r_in = R_OUT - WALL - 0.0006
    liq = cylinder(f"liquid{x}", r_in, fill, (x, 0, inner_floor + fill / 2), None, verts=128)
    lm = mat(f"liqm{x}", (0.75, 0.9, 1.0), rough=0.0, transmission=1.0, ior=1.33)
    # faint volumetric glow inside the liquid
    nt = lm.node_tree; ve = nt.nodes.new("ShaderNodeVolumePrincipled")
    ve.inputs["Density"].default_value = 0.0; ve.inputs["Emission Color"].default_value = (*glow_col, 1); ve.inputs["Emission Strength"].default_value = glow_strength * 0.22; ve.inputs["Absorption Color"].default_value = (*glow_col, 1); ve.inputs["Density"].default_value = 0.0
    nt.links.new(ve.outputs[0], nt.nodes["Material Output"].inputs["Volume"]); liq.data.materials.append(lm)
    # particles (density identical in both, so count is proportional to volume)
    me = bpy.data.meshes.new(f"pts{x}"); verts = []
    for _ in range(particles):
        a = random.random() * 2 * math.pi; rr = (r_in - 0.002) * math.sqrt(random.random())
        verts.append((x + rr * math.cos(a), rr * math.sin(a), inner_floor + 0.002 + random.random() * (fill - 0.004)))
    me.from_pydata(verts, [], []); po = link(bpy.data.objects.new(f"particles{x}", me))
    gn = po.modifiers.new("inst", "NODES"); tree = bpy.data.node_groups.new(f"inst{x}", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = tree.nodes.new("NodeGroupInput"); go = tree.nodes.new("NodeGroupOutput")
    ico = tree.nodes.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.0007; ico.inputs["Subdivisions"].default_value = 1
    iop = tree.nodes.new("GeometryNodeInstanceOnPoints"); rnd = tree.nodes.new("FunctionNodeRandomValue"); rnd.inputs[2].default_value = 0.4; rnd.inputs[3].default_value = 1.6
    sm = tree.nodes.new("GeometryNodeSetMaterial"); pm = emission(f"pm{x}", glow_col, glow_strength); sm.inputs["Material"].default_value = pm
    tree.links.new(gi.outputs[0], iop.inputs["Points"]); tree.links.new(ico.outputs["Mesh"], iop.inputs["Instance"])
    tree.links.new(rnd.outputs[1], iop.inputs["Scale"]); tree.links.new(iop.outputs[0], sm.inputs["Geometry"]); tree.links.new(sm.outputs[0], go.inputs[0])
    gn.node_group = tree
    # surface line (meniscus) glow
    surf = cylinder(f"surface{x}", r_in, 0.0006, (x, 0, inner_floor + fill), emission(f"sm{x}", surface_col, glow_strength * 0.9), verts=128)
    return inner_floor + fill

XA, XB = -0.17, 0.17
top_a = graduated_cylinder(XA, FILL_A, (0.45, 0.6, 0.85), 4.0, 900, (0.55, 0.7, 0.95))
B_LOW = os.environ.get("B_LOW") == "1"   # plate for the rise: B starts at the 5.3% level, same density
top_b = graduated_cylinder(XB, FILL_A if B_LOW else FILL_B, CYAN, 9.0, 900 if B_LOW else 2683, (1.0, 0.72, 0.42))   # 900 * 15.8/5.3 = 2683: same density in both
for L in (point("glow_a", (XA, 0, BENCH_Z + FILL_A * 0.5), 1.2, (0.45, 0.6, 0.85), radius=0.04),
          point("glow_b", (XB, 0, BENCH_Z + (FILL_A if B_LOW else FILL_B) * 0.5), 4.0, CYAN, radius=0.05),
          point("amber_b", (XB, 0, top_b + 0.01), 0.8, AMBER, radius=0.03)):
    L.visible_camera = False; L.visible_transmission = False; L.visible_glossy = False

# ---------- light & atmosphere ----------
key = spot("key", (0.05, -0.25, 2.55), (0, 0.05, BENCH_Z), 110, angle=34, blend=0.6, color=(0.86, 0.9, 1.0), radius=0.25)
# light linking: the key lights the bench and glass only, not the background shelves (their plank edges read as a line)
excl = bpy.data.collections.new("key_exclude"); sc.collection.children.link(excl)
for o in SHELVES: excl.objects.link(o)
key.light_linking.receiver_collection = excl
for co in excl.collection_objects: co.light_linking.link_state = "EXCLUDE"
rim = area("rim", (0.0, 0.85, 1.5), (0, 0, 1.15), 60, size=1.2, size_y=0.35, color=(0.45, 0.65, 1.0)); rim.visible_camera = False; rim.visible_transmission = False; rim.visible_volume_scatter = False
area("fill", (-1.4, -1.6, 1.4), (0, 0, 1.1), 4, size=2.0, color=(0.55, 0.6, 0.8))
sw = area("shelf_wash", (0, 2.2, 2.6), (0, 3.4, 1.0), 45, size=3.5, size_y=0.6, color=(0.35, 0.5, 0.9))
for px, pz in ((-0.9, 1.62), (1.15, 0.72)):
    point("practical", (px, 3.25, pz), 6, (0.5, 0.7, 1.0), radius=0.08)
world_color(sc, (0.004, 0.006, 0.014), 1.0)
haze = box("haze", (6, 6, 3.2), (0, 1.0, 1.6), volume_mat("hazev", density=0.018, color=(0.8, 0.85, 1.0), anisotropy=0.55))

# ---------- camera: 50 mm, slightly low, both cylinders centred and sharp ----------
cam = camera(sc, (0.0, -1.05, 1.30), (0.0, 0.0, 1.17), lens=32, fstop=4.0, focus=(0, -R_OUT, 1.15))

render_setup(sc, opt, exposure=-0.2)
grade(sc, lift=(0.985, 0.99, 1.04), gain=(1.0, 1.0, 1.0), vignette=0.22, glare=0.35)
render(sc, opt["out"] or ROOT / "lookdev" / "blender_v1" / "S3_science_B06_raw.png")
