"""S4 · B04 (15.02–18.32 s; "साइंस" at 17.26 s) · "this is not just imagination, there is science behind it".
Illustrative only: a glowing network of nodes inside a translucent brain-like form. No region is named or implied,
and nothing here is a scan. AMBER=1 lights one cluster amber (the plate the edit cuts to on "साइंस").
"""
import bpy, bmesh, os, math, random, sys
from pathlib import Path
from mathutils import Vector, kdtree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import *

opt = args(); sc = reset(); random.seed(11)
AMBER_ON = os.environ.get("AMBER", "0") == "1"
C = Vector((0, 0, 1.4))                       # centre of the form
RX, RY, RZ = 0.80, 0.80, 0.50                 # half-extents (x = across, y = front-back, z = up)
OFF = RX * 0.5 * 0.8 + 0.012                  # lobe centre offset: the flattened inner faces nearly touch

# ---------- the translucent form: two lobes with soft folds, lit only at the edges ----------
def shell_material():
    """Edges glow (fresnel) and soft fold lines (gyri) trace the surface; the rest is clear."""
    m = bpy.data.materials.new("shell"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.3
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0; L.new(lw.outputs["Facing"], pw.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.inputs["Scale"].default_value = 2.6
    wv.inputs["Distortion"].default_value = 14; wv.inputs["Detail"].default_value = 3; wv.inputs["Detail Scale"].default_value = 1.6
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.09; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    L.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    lines = nt.nodes.new("ShaderNodeMath"); lines.operation = "MULTIPLY"; lines.inputs[1].default_value = 0.55; L.new(ramp.outputs["Color"], lines.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"; add.use_clamp = True; L.new(pw.outputs[0], add.inputs[0]); L.new(lines.outputs[0], add.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.45, 0.38, 1.0, 1); em.inputs["Strength"].default_value = 2.2
    tp = nt.nodes.new("ShaderNodeBsdfTransparent"); m1 = nt.nodes.new("ShaderNodeMixShader")
    L.new(add.outputs[0], m1.inputs[0]); L.new(tp.outputs[0], m1.inputs[1]); L.new(em.outputs[0], m1.inputs[2])
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.2; m2 = nt.nodes.new("ShaderNodeMixShader"); m2.inputs[0].default_value = 0.06
    o = nt.nodes.new("ShaderNodeOutputMaterial"); L.new(m1.outputs[0], m2.inputs[1]); L.new(gl.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], o.inputs[0])
    return m
shell_m = shell_material()
for side in (-1, 1):
    me = bpy.data.meshes.new("lobe"); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=128, v_segments=64, radius=1.0); b.to_mesh(me); b.free()
    lobe = link(bpy.data.objects.new(f"lobe{side}", me))
    lobe.location = C + Vector((side * OFF, 0, 0)); lobe.scale = (RX * 0.5, RY, RZ)
    for v in me.vertices:
        if v.co.z < 0: v.co.z *= 0.72
        if v.co.y > 0: v.co.z *= 1.0 + 0.12 * v.co.y
        if v.co.x * side < 0: v.co.x *= 0.8      # slightly flatter inner (medial) face
    for p in me.polygons: p.use_smooth = True
    tx = bpy.data.textures.new(f"folds{side}", "MARBLE"); tx.marble_type = "SHARPER"; tx.noise_scale = 0.11; tx.turbulence = 7; tx.noise_depth = 3
    d = lobe.modifiers.new("folds", "DISPLACE"); d.texture = tx; d.strength = 0.05; d.texture_coords = "GLOBAL"
    me.materials.append(shell_m)

# ---------- the network: nodes inside the form, each joined to its nearest neighbours ----------
def inside(p):
    q = p - C; lx = abs(q.x) - OFF
    return (lx / (RX * 0.5)) ** 2 + (q.y / RY) ** 2 + (q.z / RZ) ** 2 < 0.86
pts = []
while len(pts) < 760:
    p = C + Vector((random.uniform(-RX * 1.05, RX * 1.05), random.uniform(-RY, RY), random.uniform(-RZ, RZ)))
    if inside(p): pts.append(p)
CL = C + Vector((0.20, -0.36, 0.22))           # the cluster that lights up: an arbitrary spot, not a named region
in_cl = [(p - CL).length < 0.17 for p in pts]
kd = kdtree.KDTree(len(pts))
for i, p in enumerate(pts): kd.insert(p, i)
kd.balance()
edges = set()
for i, p in enumerate(pts):
    for (_, j, dist) in kd.find_n(p, 4)[1:]:
        if dist < 0.2: edges.add((min(i, j), max(i, j)))

cyan_node = emission("node_c", (0.35, 0.85, 1.0), 14); violet_node = emission("node_v", (0.62, 0.45, 1.0), 10)
amber_node = emission("node_a", AMBER, 40)
cyan_link = emission("link_c", (0.3, 0.7, 1.0), 2.2); amber_link = emission("link_a", AMBER, 9)

def node_mesh(name, plist, material, r):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in plist], [], []); ob = link(bpy.data.objects.new(name, me))
    gn = ob.modifiers.new("inst", "NODES"); tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = tree.nodes.new("NodeGroupInput"); go = tree.nodes.new("NodeGroupOutput"); ico = tree.nodes.new("GeometryNodeMeshIcoSphere")
    ico.inputs["Radius"].default_value = r; ico.inputs["Subdivisions"].default_value = 2
    iop = tree.nodes.new("GeometryNodeInstanceOnPoints"); rnd = tree.nodes.new("FunctionNodeRandomValue"); rnd.inputs[2].default_value = 0.5; rnd.inputs[3].default_value = 1.7
    sm = tree.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = material
    L = tree.links; L.new(gi.outputs[0], iop.inputs["Points"]); L.new(ico.outputs["Mesh"], iop.inputs["Instance"]); L.new(rnd.outputs[1], iop.inputs["Scale"])
    L.new(iop.outputs[0], sm.inputs["Geometry"]); L.new(sm.outputs[0], go.inputs[0]); gn.node_group = tree
    return ob

lit = [p for p, c in zip(pts, in_cl) if c and AMBER_ON]
rest = [p for p, c in zip(pts, in_cl) if not (c and AMBER_ON)]
node_mesh("nodes_c", rest[0::2], cyan_node, 0.0055); node_mesh("nodes_v", rest[1::2], violet_node, 0.005)
if lit: node_mesh("nodes_a", lit, amber_node, 0.008)

def link_curves(name, pairs, material, r):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1
    for i, j in pairs:
        a, b = pts[i], pts[j]; mid = (a + b) / 2 + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * 0.02
        sp = cu.splines.new("NURBS"); sp.points.add(2)
        for k, q in enumerate((a, mid, b)): sp.points[k].co = (q.x, q.y, q.z, 1)
        sp.use_endpoint_u = True; sp.order_u = 3
    ob = link(bpy.data.objects.new(name, cu)); cu.materials.append(material); return ob
amb_pairs = [e for e in edges if AMBER_ON and in_cl[e[0]] and in_cl[e[1]]]
link_curves("links_c", [e for e in edges if e not in set(amb_pairs)], cyan_link, 0.0011)
if amb_pairs: link_curves("links_a", amb_pairs, amber_link, 0.0016)
if AMBER_ON:
    gl = point("cluster_glow", tuple(CL), 3.0, AMBER, radius=0.1); gl.visible_camera = False

# ---------- space ----------
world_color(sc, (0.003, 0.004, 0.012), 1.0)
box("haze", (8, 8, 5), (0, 0, 1.5), volume_mat("hazev", density=0.03, color=(0.7, 0.75, 1.0), anisotropy=0.4))
rim = area("rim", (0.9, 1.8, 2.4), tuple(C), 30, size=1.5, color=(0.45, 0.4, 1.0)); rim.visible_camera = False
# a few slow far motes for depth
dust = bpy.data.meshes.new("motes"); dust.from_pydata([(random.uniform(-2, 2), random.uniform(-1.5, 3), random.uniform(0.2, 2.8)) for _ in range(180)], [], [])
node_mesh("motes", [Vector(v.co) for v in dust.vertices], emission("mote_m", (0.5, 0.55, 1.0), 3), 0.003)

if os.environ.get("BRAIN_CAM", "top") == "open":   # the opening: low three-quarter, close, inside the glow of the network
    cam = camera(sc, (-0.75, -1.55, 1.70), tuple(C + Vector((0.0, 0.0, 0.05))), lens=30, fstop=2.2, focus=tuple(C + Vector((-0.25, -0.45, 0.0))))
else:
    cam = camera(sc, (0.55, -2.05, 2.95), tuple(C + Vector((0.02, 0.0, -0.02))), lens=26, fstop=2.8, focus=tuple(CL if AMBER_ON else C + Vector((0.2, -0.36, 0.2))))
print("CENTER", tuple(round(c, 3) for c in C))
render_setup(sc, opt, exposure=-0.3)
sc.cycles.transparent_max_bounces = 32
grade(sc, lift=(0.985, 0.98, 1.04), gain=(1.0, 1.0, 1.0), vignette=0.25, glare=0.5)
render(sc, opt["out"] or ROOT / "film" / "plates" / "brain_test.png")
