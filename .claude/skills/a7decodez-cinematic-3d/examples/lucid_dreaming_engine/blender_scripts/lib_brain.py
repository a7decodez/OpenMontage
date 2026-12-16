"""A glowing, illustrative brain for the v3 opening: two hemispheres with frontal and temporal shape, a cerebellum and a
brain stem, cortical folds on a clear shell, the central and lateral sulci drawn as landmarks, and a prefrontal region
that can be lit (pfc_on). Proportions follow a standard lateral view; it is a simplified model, not a scan. The old
decorative network is off by default (n_nodes=0).

build_brain(origin, basis, size) places it anywhere: basis columns are the brain's (right, forward, up) in the world,
size is its front-to-back length in metres. Used by s4_brain_v3.py (the full brain) and by s1_bedroom_b01.py with
XRAY=1 (the same brain inside the sleeper's head, rendered alone over a transparent film).
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, kdtree
from lib_scene import link, emission


def _shell_material(strength=2.2, pfc_on=0.0):
    m = bpy.data.materials.new("shell3"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.3
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0; L.new(lw.outputs["Facing"], pw.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.inputs["Scale"].default_value = 4.2
    wv.inputs["Distortion"].default_value = 14; wv.inputs["Detail"].default_value = 3; wv.inputs["Detail Scale"].default_value = 1.6
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.08; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    L.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    lines = nt.nodes.new("ShaderNodeMath"); lines.operation = "MULTIPLY"; lines.inputs[1].default_value = 0.26; L.new(ramp.outputs["Color"], lines.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"; add.use_clamp = True; L.new(pw.outputs[0], add.inputs[0]); L.new(lines.outputs[0], add.inputs[1])
    # anatomical landmarks (central and lateral sulci) drawn brighter than the gyri; the prefrontal region can be lit
    lm = nt.nodes.new("ShaderNodeAttribute"); lm.attribute_name = "lm"
    pf = nt.nodes.new("ShaderNodeAttribute"); pf.attribute_name = "pfc"
    geo = nt.nodes.new("ShaderNodeNewGeometry")            # only the surfaces that face the camera carry the marks
    front = nt.nodes.new("ShaderNodeMath"); front.operation = "SUBTRACT"; front.inputs[0].default_value = 1.0; L.new(geo.outputs["Backfacing"], front.inputs[1])
    lmf = nt.nodes.new("ShaderNodeMath"); lmf.operation = "MULTIPLY"; L.new(lm.outputs["Fac"], lmf.inputs[0]); L.new(front.outputs[0], lmf.inputs[1])
    pff = nt.nodes.new("ShaderNodeMath"); pff.operation = "MULTIPLY"; L.new(pf.outputs["Fac"], pff.inputs[0]); L.new(front.outputs[0], pff.inputs[1])
    lmk = nt.nodes.new("ShaderNodeMath"); lmk.operation = "MULTIPLY"; lmk.inputs[1].default_value = 0.55; L.new(lmf.outputs[0], lmk.inputs[0])
    pfk = nt.nodes.new("ShaderNodeMath"); pfk.operation = "MULTIPLY"; pfk.inputs[1].default_value = 0.30 * pfc_on; L.new(pff.outputs[0], pfk.inputs[0])
    add2 = nt.nodes.new("ShaderNodeMath"); add2.operation = "ADD"; add2.use_clamp = True; L.new(add.outputs[0], add2.inputs[0]); L.new(lmk.outputs[0], add2.inputs[1])
    add3 = nt.nodes.new("ShaderNodeMath"); add3.operation = "ADD"; add3.use_clamp = True; L.new(add2.outputs[0], add3.inputs[0]); L.new(pfk.outputs[0], add3.inputs[1])
    add = add3
    mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"; mixc.inputs[6].default_value = (0.45, 0.38, 1.0, 1); mixc.inputs[7].default_value = (1.0, 0.55, 0.18, 1)
    pfm = nt.nodes.new("ShaderNodeMath"); pfm.operation = "MULTIPLY"; pfm.inputs[1].default_value = 0.85 * pfc_on; L.new(pff.outputs[0], pfm.inputs[0]); L.new(pfm.outputs[0], mixc.inputs[0])
    lmc = nt.nodes.new("ShaderNodeMix"); lmc.data_type = "RGBA"; L.new(lmf.outputs[0], lmc.inputs[0]); L.new(mixc.outputs[2], lmc.inputs[6]); lmc.inputs[7].default_value = (0.70, 0.90, 1.0, 1)
    em = nt.nodes.new("ShaderNodeEmission"); L.new(lmc.outputs[2], em.inputs["Color"]); em.inputs["Strength"].default_value = strength
    tp = nt.nodes.new("ShaderNodeBsdfTransparent"); m1 = nt.nodes.new("ShaderNodeMixShader")
    L.new(add.outputs[0], m1.inputs[0]); L.new(tp.outputs[0], m1.inputs[1]); L.new(em.outputs[0], m1.inputs[2])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); L.new(m1.outputs[0], o.inputs[0])
    return m


# ---- the shape, in brain units: x right, y forward, z up; length 1.0 front to back ----
HW, HL, HH = 0.205, 0.50, 0.33          # one hemisphere: half width, half length, half height
GAP = 0.012                             # the fissure between the hemispheres


def _hemi_point(side, u):
    """Unit sphere (u, v) -> a hemisphere surface point with frontal, temporal and occipital shape."""
    x, y, z = u.x, u.y, u.z
    if z < 0: z *= 0.78                                             # flatter underside
    if y > 0.35 and z < 0: z *= 1.0 - 0.45 * (y - 0.35) / 0.65      # frontal underside rises (above the eyes)
    if y > 0: x *= 1.0 - 0.18 * y                                   # narrower toward the front
    if y < -0.5: x *= 1.0 - 0.25 * (-y - 0.5) / 0.5; z *= 1.0 - 0.15 * (-y - 0.5) / 0.5   # occipital pole
    t = math.exp(-((y - 0.05) / 0.32) ** 2) * max(0.0, -z) * max(0.0, abs(x) - 0.25) / 0.75
    z -= 0.55 * t                                                   # the temporal lobe hangs low at the side
    s = math.exp(-((y - 0.12) / 0.18) ** 2) * math.exp(-((z + 0.08) / 0.10) ** 2) * max(0.0, abs(x) - 0.55) / 0.45
    x *= 1.0 - 0.10 * s                                             # a shallow lateral groove above it
    if side * x < 0: x *= 0.55                                      # flat inner (medial) face
    return Vector((side * (GAP + HW) + x * HW, y * HL, z * HH + 0.02))


def _seg_dist(y, z, a, b):
    ay, az = a; by, bz = b; vy, vz = by - ay, bz - az
    t = max(0.0, min(1.0, ((y - ay) * vy + (z - az) * vz) / (vy * vy + vz * vz)))
    return math.hypot(y - (ay + t * vy), z - (az + t * vz))


# Landmarks on the lateral surface, in brain units (y forward, z up; after Gray's Anatomy / standard lateral view):
# the central sulcus runs from just behind the midpoint of the top down and forward toward the lateral sulcus; the
# lateral (Sylvian) sulcus rises backward from the front of the temporal pole. Frontal lobe ahead of the central
# sulcus, temporal lobe below the lateral sulcus. The prefrontal cortex is the frontal lobe ahead of the motor and
# premotor strips (dorsolateral and frontopolar), the region lucid-dreaming fMRI work reports as more active.
CENTRAL = ((-0.04, 0.37), (0.08, 0.02))
LATERAL = ((0.24, -0.10), (-0.20, 0.04))


def _smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def _landmarks(side, p):
    lx = side * (p.x - side * (GAP + HW)) / HW                     # >0 on the outer (lateral) face
    y, z = p.y / HL * 0.5, (p.z - 0.02) / HH * 0.33                 # back to the unit shape (length 1)
    lat_face = max(0.0, min(1.0, (lx + 0.15) / 0.35))              # lateral and top, not the flat medial face
    w = 0.0085
    lm = math.exp(-(_seg_dist(y, z, *CENTRAL) / w) ** 2) * max(0.0, min(1.0, (lx + 0.55) / 0.3))
    lm = max(lm, math.exp(-(_seg_dist(y, z, *LATERAL) / w) ** 2) * max(0.0, min(1.0, (lx - 0.35) / 0.3)))
    # prefrontal: ahead of a line parallel to the central sulcus, about 0.17 forward of it, and above the lateral sulcus
    ahead = y - (0.13 + (0.37 - z) * 0.12)
    above = z - (-0.10 + (y - 0.24) * (-0.14 / 0.44)) - 0.01
    pfc = _smooth(ahead / 0.09) * _smooth(above / 0.06 + 0.5) * (0.55 + 0.45 * lat_face)
    return lm, pfc


def _inside_hemi(p):
    for side in (-1, 1):
        q = Vector(((p.x - side * (GAP + HW)) / HW, p.y / HL, (p.z - 0.02) / HH))
        if q.z < 0: q.z /= 0.78
        if q.length < 0.86: return True
    return False


CB_C, CB_R = Vector((0.0, -0.36, -0.25)), Vector((0.30, 0.15, 0.12))   # cerebellum: under the back of the hemispheres


def build_brain(origin, basis, size, n_nodes=0, seed=11, node_r=0.0055, link_r=0.0011, shell_strength=2.2, node_gain=1.0, pfc_on=0.0):
    random.seed(seed)
    M = Matrix.Translation(Vector(origin)) @ (Matrix(basis).to_4x4() if len(basis) == 3 else Matrix(basis)) @ Matrix.Scale(size, 4)
    shell = _shell_material(shell_strength, pfc_on); objs = []

    def mesh_obj(name, b):
        me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); ob = link(bpy.data.objects.new(name, me))
        ob.matrix_world = M; me.materials.append(shell)
        for p in me.polygons: p.use_smooth = True
        objs.append(ob); return ob

    for side in (-1, 1):                                            # hemispheres
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=256, v_segments=128, radius=1.0)
        for v in b.verts: v.co = _hemi_point(side, v.co.copy())
        att = [_landmarks(side, v.co) for v in b.verts]
        ob = mesh_obj(f"hemi{side}", b)
        for nm, k in (("lm", 0), ("pfc", 1)):
            a = ob.data.attributes.new(nm, "FLOAT", "POINT"); a.data.foreach_set("value", [q[k] for q in att])
        tx = bpy.data.textures.new(f"gyri{side}", "MARBLE"); tx.marble_type = "SHARPER"; tx.noise_scale = 0.07; tx.turbulence = 7; tx.noise_depth = 3
        d = ob.modifiers.new("gyri", "DISPLACE"); d.texture = tx; d.strength = 0.018; d.texture_coords = "LOCAL"
    for side in (-1, 1):                                            # cerebellum, two halves, finer folds
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=64, v_segments=32, radius=1.0)
        for v in b.verts:
            c = v.co.copy(); v.co = CB_C + Vector((side * 0.16 + c.x * CB_R.x * 0.62, c.y * CB_R.y, c.z * CB_R.z))
        ob = mesh_obj(f"cereb{side}", b)
        tx = bpy.data.textures.new(f"folia{side}", "WOOD"); tx.wood_type = "BANDNOISE"; tx.noise_scale = 0.02; tx.turbulence = 2
        d = ob.modifiers.new("folia", "DISPLACE"); d.texture = tx; d.strength = 0.008; d.texture_coords = "LOCAL"
    b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=0.055, radius2=0.075, depth=0.36)   # brain stem
    for v in b.verts:
        c = v.co.copy(); v.co = Vector((c.x, -0.16 + c.z * 0.25, -0.36 + c.z))
    mesh_obj("stem", b)

    if n_nodes <= 0: return objs, M      # the film's brain has no invented network: anatomy only
    # network: nodes inside the hemispheres (and a few in the cerebellum), each joined to its nearest neighbours
    pts = []
    while len(pts) < n_nodes:
        p = Vector((random.uniform(-0.45, 0.45), random.uniform(-0.5, 0.5), random.uniform(-0.3, 0.33)))
        if _inside_hemi(p): pts.append(p)
    for _ in range(n_nodes // 12):
        q = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if q.length < 0.8: pts.append(CB_C + Vector((q.x * CB_R.x, q.y * CB_R.y, q.z * CB_R.z)))
    kd = kdtree.KDTree(len(pts))
    for i, p in enumerate(pts): kd.insert(p, i)
    kd.balance(); edges = set()
    for i, p in enumerate(pts):
        for (_, j, dist) in kd.find_n(p, 4)[1:]:
            if dist < 0.13: edges.add((min(i, j), max(i, j)))
    W = [M @ p for p in pts]
    cyan_node = emission("node_c3", (0.35, 0.85, 1.0), 14 * node_gain); violet_node = emission("node_v3", (0.62, 0.45, 1.0), 10 * node_gain)
    objs.append(_points("nodes_c3", W[0::2], cyan_node, node_r)); objs.append(_points("nodes_v3", W[1::2], violet_node, node_r * 0.9))
    cu = bpy.data.curves.new("links3", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = link_r; cu.bevel_resolution = 1
    for i, j in edges:
        a, c = W[i], W[j]; mid = (a + c) / 2 + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * 0.012 * size
        sp = cu.splines.new("NURBS"); sp.points.add(2)
        for k, q in enumerate((a, mid, c)): sp.points[k].co = (q.x, q.y, q.z, 1)
        sp.use_endpoint_u = True; sp.order_u = 3
    lk = link(bpy.data.objects.new("links3", cu)); cu.materials.append(emission("link_c3", (0.3, 0.7, 1.0), 2.2 * node_gain)); objs.append(lk)
    return objs, M


def _points(name, plist, material, r):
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
