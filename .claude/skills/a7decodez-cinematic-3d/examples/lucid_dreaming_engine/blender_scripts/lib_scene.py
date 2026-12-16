"""Shared helpers for the Lucid Dreaming preview scenes (Blender 4.2, Cycles CPU).

Run a scene with:  blender -b --python blender/scripts/<scene>.py -- [--samples N] [--res 1080] [--out path]
"""
import bpy
import os, bmesh, math, sys, json
from mathutils import Vector, Matrix, Euler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # project root
ASSETS = ROOT / "blender" / "assets"
PH = ASSETS / "polyhaven"
CHAR_OLD = ASSETS / "character" / "dreamer_v2.glb"
CHAR_ANIME = ASSETS / "character" / "anime" / "heroine_vrm1_pixiv_sample.glb"   # v6: the heroine (VRM, pixiv, VPL 1.0: commercial use allowed)
ANIME = os.environ.get("HEROINE", "anime") == "anime"
CHAR = CHAR_ANIME if ANIME else CHAR_OLD

# ---------- palette (linear-ish sRGB picks) ----------
MIDNIGHT = (0.010, 0.016, 0.045); VIOLET = (0.20, 0.13, 0.42); CYAN = (0.25, 0.80, 0.95)
AMBER = (1.0, 0.55, 0.22); MOON = (0.62, 0.72, 1.0)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"samples": 256, "res": 1080, "out": None, "preview": False}
    i = 0
    while i < len(a):
        k = a[i].lstrip("-")
        if k == "preview": o["preview"] = True; i += 1; continue
        o[k] = a[i + 1]; i += 2
    o["samples"] = int(o["samples"]); o["res"] = int(o["res"])
    return o


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def render_setup(sc, opt, exposure=0.0, look="AgX - Medium High Contrast"):
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = opt["samples"]; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 8; sc.cycles.volume_bounces = 1; sc.cycles.transparent_max_bounces = 48   # v3: layered soft hair cards need the depth
    sc.cycles.caustics_reflective = True; sc.cycles.caustics_refractive = True
    sc.cycles.filter_width = 1.0; sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"   # v6d: crisper
    sc.cycles.blur_glossy = 0.5; sc.cycles.sample_clamp_indirect = 8
    w = opt["res"]; sc.render.resolution_x = w; sc.render.resolution_y = int(round(w * 16 / 9)); sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    try: sc.view_settings.look = look
    except TypeError: pass
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    sc.render.film_transparent = False
    try: sc.render.threads_mode = "AUTO"
    except Exception: pass


def grade(sc, lift=(0.97, 0.98, 1.06), gamma=(1.0, 1.0, 1.02), gain=(1.02, 1.0, 0.98), vignette=0.18, glare=0.25):
    """Filmic finish in the compositor: subtle bloom (fog glow), lift/gamma/gain, soft vignette."""
    if os.environ.get("PLATE") == "1": vignette = 0.0     # plates move in the edit: the vignette is added there, fixed to the frame
    sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers"); comp = nt.nodes.new("CompositorNodeComposite")
    g = nt.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.quality = "HIGH"; g.threshold = 1.2; g.size = 8; g.mix = -1 + glare
    cb = nt.nodes.new("CompositorNodeColorBalance"); cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = lift; cb.gamma = gamma; cb.gain = gain
    # vignette: ellipse mask -> blur -> multiply
    em = nt.nodes.new("CompositorNodeEllipseMask"); em.width = 0.95; em.height = 0.92
    bl = nt.nodes.new("CompositorNodeBlur"); bl.size_x = bl.size_y = 300; bl.use_relative = False
    mx = nt.nodes.new("CompositorNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = vignette
    inv = nt.nodes.new("CompositorNodeMixRGB"); inv.blend_type = "MIX"; inv.inputs[1].default_value = (0, 0, 0, 1); inv.inputs[2].default_value = (1, 1, 1, 1)
    L = nt.links
    L.new(rl.outputs["Image"], g.inputs["Image"]); L.new(g.outputs["Image"], cb.inputs["Image"])
    L.new(em.outputs["Mask"], bl.inputs["Image"]); L.new(bl.outputs["Image"], inv.inputs[0])
    L.new(cb.outputs["Image"], mx.inputs[1]); L.new(inv.outputs["Image"], mx.inputs[2])
    L.new(mx.outputs["Image"], comp.inputs["Image"])


def style_upgrade(sc):
    """v5 look (premium semi-realistic anime cinematic), applied to every shot with her, on the existing model:
    even, soft skin with warm subsurface and little shine; a catchlight that lives only in reflections (eyes, lips);
    a cool rim that touches only her (light linking), separating hair and shoulders from the night; a hair sheen
    ring; a crisper fabric weave. Nothing changes her identity, proportions or the scene's own lighting design."""
    if os.environ.get("STYLE5", "1") != "1": return
    body = next((o for o in sc.objects if o.type == "MESH" and any(m and m.name.lower() == "skin" for m in o.data.materials)), None)
    if body is None or sc.camera is None: return
    for m in body.data.materials:
        if not m or not m.use_nodes: continue
        P = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not P: continue
        n = m.name.lower()
        if n.startswith("skin") and ANIME:     # v6c: less subsurface glow, so her face keeps its shape in strong light
            P.inputs["Subsurface Weight"].default_value = 0.20; P.inputs["Roughness"].default_value = 0.55
        elif n == "skin":
            P.inputs["Subsurface Weight"].default_value = 0.42; P.inputs["Subsurface Scale"].default_value = 0.011
            P.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.26)
            P.inputs["Roughness"].default_value = 0.56; P.inputs["Specular IOR Level"].default_value = 0.32
            P.inputs["Coat Weight"].default_value = 0.0; P.inputs["Sheen Weight"].default_value = 0.12
            nm = P.inputs["Normal"].links[0].from_node if P.inputs["Normal"].links else None
            if nm is not None and "Strength" in nm.inputs: nm.inputs["Strength"].default_value = min(nm.inputs["Strength"].default_value, 0.45)   # smoother, less pore
        elif n == "eyes" and not ANIME:
            P.inputs["Roughness"].default_value = 0.02; P.inputs["Coat Weight"].default_value = 1.0; P.inputs["Coat Roughness"].default_value = 0.0
        elif n in ("eyebrows", "eyelashes"):
            P.inputs["Roughness"].default_value = 0.6
        elif n.startswith("hair") and ANIME:     # v6d: a soft satin sheen; the strong sheen turned the crown into a white plastic cap
            P.inputs["Roughness"].default_value = 0.42; P.inputs["Sheen Weight"].default_value = 0.12; P.inputs["Specular IOR Level"].default_value = 0.35
        elif n == "hair":
            P.inputs["Roughness"].default_value = 0.34; P.inputs["Sheen Weight"].default_value = 0.5
        elif n in ("outfit", "jersey"):
            P.inputs["Sheen Weight"].default_value = max(0.5, P.inputs["Sheen Weight"].default_value)
            nm = P.inputs["Normal"].links[0].from_node if P.inputs["Normal"].links else None
            if nm is not None and "Strength" in nm.inputs: nm.inputs["Strength"].default_value = max(nm.inputs["Strength"].default_value, 1.2)
    hs = bpy.data.materials.get("hair_strands")
    if hs:
        hb = next((n for n in hs.node_tree.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)
        if hb: hb.inputs["Roughness"].default_value = 0.22; hb.inputs["Coat"].default_value = 0.25
    arm = body.parent if body.parent and body.parent.type == "ARMATURE" else next((o for o in sc.objects if o.type == "ARMATURE"), None)
    head = (arm.matrix_world @ arm.pose.bones["Head"].head) if arm else body.matrix_world.translation
    cam = sc.camera.matrix_world.translation; fwd = (head - cam).normalized()
    from mathutils import Vector
    side = fwd.cross(Vector((0, 0, 1))).normalized()
    # the catchlight: small and bright, close to the lens, seen only in reflections
    cl = area("catchlight", tuple(cam + fwd * 0.25 * (head - cam).length + side * 0.08 + Vector((0, 0, 0.10))), tuple(head), 0.35 * (head - cam).length ** 2,
              size=0.02, color=(0.92, 0.95, 1.0))
    cl.visible_diffuse = False; cl.visible_transmission = False; cl.visible_volume_scatter = False
    # the rim: behind her, above, cool; linked to her only
    coll = bpy.data.collections.new("her_rx"); sc.collection.children.link(coll)
    for o in sc.objects:
        if o is body or o.name.startswith("hair_strands"): coll.objects.link(o)
    rim = area("rim_her", tuple(head + fwd * 1.2 - side * 0.7 + Vector((0, 0, 0.8))), tuple(head), 45.0, size=0.6, color=(0.70, 0.80, 1.0))
    try: rim.light_linking.receiver_collection = coll
    except Exception as e: print("light linking unavailable", e)
    print("STYLE5 applied", flush=True)


def render(sc, out):
    style_upgrade(sc)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    plate = os.environ.get("PLATE") == "1"
    if plate: _plate_outputs(sc, Path(out))
    sc.render.filepath = str(out); bpy.ops.render.render(write_still=True); print("WROTE", out)
    if plate:
        d = Path(out).parent; got = sorted(d.glob(Path(out).stem + "_depth*.exr"))
        if got: got[-1].replace(d / (Path(out).stem + "_depth.exr"))
        print("WROTE depth + camera for", out)


def _plate_outputs(sc, out):
    """Plate mode (PLATE=1): also write planar camera depth (EXR) and the camera intrinsics (JSON) beside the image,
    so the edit can move a virtual camera through the still with correct parallax."""
    import json
    sc.view_layers[0].use_pass_z = True
    if not sc.use_nodes: sc.use_nodes = True
    nt = sc.node_tree
    rl = next((n for n in nt.nodes if n.bl_idname == "CompositorNodeRLayers"), None) or nt.nodes.new("CompositorNodeRLayers")
    fo = nt.nodes.new("CompositorNodeOutputFile"); fo.base_path = str(out.parent)
    fo.format.file_format = "OPEN_EXR"; fo.format.color_depth = "32"; fo.format.exr_codec = "ZIP"
    fo.file_slots[0].path = out.stem + "_depth"
    nt.links.new(rl.outputs["Depth"], fo.inputs[0])
    if not any(n.bl_idname == "CompositorNodeComposite" for n in nt.nodes):
        comp = nt.nodes.new("CompositorNodeComposite"); nt.links.new(rl.outputs["Image"], comp.inputs["Image"])
    c = sc.camera; cd = c.data
    json.dump({"lens": cd.lens, "sensor": cd.sensor_width, "sensor_fit": cd.sensor_fit, "shift": [cd.shift_x, cd.shift_y],
               "res": [sc.render.resolution_x, sc.render.resolution_y], "loc": list(c.matrix_world.translation),
               "matrix": [list(r) for r in c.matrix_world]}, open(out.parent / (out.stem + "_cam.json"), "w"), indent=1)


# ---------- world ----------
def world_hdri(sc, hdr, strength=1.0, rot_z=0.0, tint=(1, 1, 1), sat=1.0, bg_strength=None):
    w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(rot_z)
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(str(hdr))
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = sat
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
    mul.inputs[7].default_value = (*tint, 1)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld"); L = nt.links
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    L.new(env.outputs["Color"], hsv.inputs["Color"]); L.new(hsv.outputs["Color"], mul.inputs[6]); L.new(mul.outputs[2], bg.inputs["Color"])
    if bg_strength is None:
        L.new(bg.outputs[0], out.inputs["Surface"])
    else:  # camera sees a different strength than lighting
        lp = nt.nodes.new("ShaderNodeLightPath"); bg2 = nt.nodes.new("ShaderNodeBackground"); bg2.inputs["Strength"].default_value = bg_strength
        L.new(mul.outputs[2], bg2.inputs["Color"]); ms = nt.nodes.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Camera Ray"], ms.inputs[0]); L.new(bg.outputs[0], ms.inputs[1]); L.new(bg2.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])
    return w


def world_color(sc, col, strength=1.0):
    w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
    return w


# ---------- materials ----------
def pbr(name, tex, scale=1.0, tint=None, rough_mul=1.0, bump=1.0, sat=1.0, val=1.0):
    """Principled material from a Poly Haven texture set (diff / nor_gl / arm or rough)."""
    d = PH / "textures" / tex / "textures"
    def f(key):
        c = sorted(d.glob(f"{tex}_{key}_*.jpg")); return c[0] if c else None
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; P = nt.nodes["Principled BSDF"]; L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    def img(p, non_color):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(p))
        if non_color: n.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    if f("diff"):
        dn = img(f("diff"), False); hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
        L.new(dn.outputs["Color"], hs.inputs["Color"]); last = hs.outputs["Color"]
        if tint:
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            L.new(last, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); last = mx.outputs[2]
        L.new(last, P.inputs["Base Color"])
    if f("arm"):
        an = img(f("arm"), True); sp = nt.nodes.new("ShaderNodeSeparateColor"); L.new(an.outputs["Color"], sp.inputs[0])
        mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = rough_mul
        L.new(sp.outputs[1], mm.inputs[0]); L.new(mm.outputs[0], P.inputs["Roughness"])
    elif f("rough"):
        rn = img(f("rough"), True); L.new(rn.outputs["Color"], P.inputs["Roughness"])
    if f("nor_gl"):
        nn = img(f("nor_gl"), True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
        L.new(nn.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], P.inputs["Normal"])
    return m


def mat(name, color=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, emit=None, emit_strength=0.0, transmission=0.0, ior=1.45, alpha=1.0, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value = (*color, 1); P.inputs["Roughness"].default_value = rough; P.inputs["Metallic"].default_value = metal
    P.inputs["Transmission Weight"].default_value = transmission; P.inputs["IOR"].default_value = ior; P.inputs["Alpha"].default_value = alpha
    P.inputs["Coat Weight"].default_value = coat; P.inputs["Subsurface Weight"].default_value = sss
    if emit:
        P.inputs["Emission Color"].default_value = (*emit, 1); P.inputs["Emission Strength"].default_value = emit_strength
    return m


def emission(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); return m


def volume_mat(name, density=0.01, color=(1, 1, 1), anisotropy=0.4, height_falloff=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = (*color, 1); v.inputs["Anisotropy"].default_value = anisotropy
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(v.outputs[0], o.inputs["Volume"])
    if height_falloff:  # density fades with object-space Z: (z0, z1)
        tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = height_falloff[0]; mr.inputs["From Max"].default_value = height_falloff[1]
        mr.inputs["To Min"].default_value = density; mr.inputs["To Max"].default_value = 0.0
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5; nz.inputs["Detail"].default_value = 3
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
        L = nt.links; L.new(tc.outputs["Object"], sp.inputs[0]); L.new(sp.outputs["Z"], mr.inputs["Value"])
        L.new(tc.outputs["Object"], nz.inputs["Vector"]); L.new(mr.outputs[0], mu.inputs[0]); L.new(nz.outputs["Fac"], mu.inputs[1])
        L.new(mu.outputs[0], v.inputs["Density"])
    return m


# ---------- geometry ----------
def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob); return ob


def box(name, size, loc, material=None, bevel=0.0, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(name, me)); ob.location = loc; ob.rotation_euler = rot
    if bevel:
        b = ob.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"; b.harden_normals = True
    if material: me.materials.append(material)
    uv_cube(ob)
    for p in me.polygons: p.use_smooth = bool(bevel)   # flat faces stay flat (smooth normals on a box bend light)
    return ob


def uv_cube(ob, size=1.0):
    """Box-project UVs in world-scale metres so textures keep real-world size."""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co; a, b = [(1, 2), (0, 2), (0, 1)][ax]
            l[uv].uv = (c[a] / size, c[b] / size)
    bm.to_mesh(me); bm.free()


def plane(name, size, loc, material=None, rot=(0, 0, 0), subdiv=0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=max(1, subdiv), y_segments=max(1, subdiv), size=0.5)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(name, me)); ob.location = loc; ob.rotation_euler = rot
    if material: me.materials.append(material)
    return ob


def cylinder(name, r, h, loc, material=None, verts=96, cap=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=verts, radius1=r, radius2=r, depth=h)
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(name, me)); ob.location = loc
    for p in me.polygons: p.use_smooth = True
    if material: me.materials.append(material)
    return ob


def import_gltf(path, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, name=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None or o.parent not in new]
    e = bpy.data.objects.new(name or Path(path).stem, None); link(e)
    for r in roots: r.parent = e
    e.location = loc; e.rotation_euler = rot; e.scale = (scale,) * 3
    return e, new


def model(aid, **kw):
    d = PH / "models" / aid
    g = sorted(d.glob("*.gltf"))
    if g: return import_gltf(g[0], **kw)
    b = sorted(d.glob("*.blend"))[0]
    with bpy.data.libraries.load(str(b)) as (src, dst): dst.objects = src.objects
    e = bpy.data.objects.new(aid, None); link(e); new = []
    for o in dst.objects:
        if o is None: continue
        link(o); new.append(o)
        if o.parent is None: o.parent = e
    e.location = kw.get("loc", (0, 0, 0)); e.rotation_euler = kw.get("rot", (0, 0, 0)); e.scale = (kw.get("scale", 1.0),) * 3
    return e, new


def bbox(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


# ---------- lights / camera ----------
def area(name, loc, target, power, size=1.0, color=(1, 1, 1), shape="RECTANGLE", size_y=None, spread=180):
    l = bpy.data.lights.new(name, "AREA"); l.energy = power; l.color = color; l.shape = shape; l.size = size
    l.size_y = size_y or size; l.spread = math.radians(spread)
    ob = link(bpy.data.objects.new(name, l)); ob.location = loc; aim(ob, target); return ob


def spot(name, loc, target, power, angle=30, blend=0.3, color=(1, 1, 1), radius=0.05):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = power; l.color = color; l.spot_size = math.radians(angle)
    l.spot_blend = blend; l.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, l)); ob.location = loc; aim(ob, target); return ob


def point(name, loc, power, color=(1, 1, 1), radius=0.05):
    l = bpy.data.lights.new(name, "POINT"); l.energy = power; l.color = color; l.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, l)); ob.location = loc; return ob


def sun(name, direction_to, strength, color=(1, 1, 1), angle=0.5):
    l = bpy.data.lights.new(name, "SUN"); l.energy = strength; l.color = color; l.angle = math.radians(angle)
    ob = link(bpy.data.objects.new(name, l)); ob.location = (0, 0, 10)
    d = Vector(direction_to).normalized(); ob.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler(); return ob


def aim(ob, target):
    d = Vector(target) - ob.location; ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(sc, loc, target, lens=50, fstop=None, focus=None, sensor=36, shift_x=0.0, shift_y=0.0):
    c = bpy.data.cameras.new("cam"); c.lens = lens; c.sensor_width = sensor; c.sensor_fit = "AUTO"
    c.shift_x = shift_x; c.shift_y = shift_y; c.clip_start = 0.02; c.clip_end = 500
    ob = link(bpy.data.objects.new("cam", c)); ob.location = loc; aim(ob, target); sc.camera = ob
    if fstop:
        c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.aperture_blades = 7
        if isinstance(focus, (int, float)): c.dof.focus_distance = focus
        elif focus is not None: c.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    return ob


# ---------- character ----------
def load_character(loc=(0, 0, 0), rot_z=0.0):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(CHAR))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    body = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    for o in new:
        if o.type == "MESH" and o is not body: o.hide_render = True; o.hide_viewport = True   # socket marker
    if ANIME:
        arm, body = adapt_vrm(new, arm)
        arm.rotation_mode = "XYZ"; arm.location = loc; arm.rotation_euler = (0, 0, math.radians(rot_z))
        anime_materials(body)
        if os.environ.get("ANIME_STRANDS", "1") == "1": add_hair_strands(body, arm, density=float(os.environ.get("HAIR_DENSITY", "90000")), length=0.024)
        return arm, body
    arm.rotation_mode = "XYZ"; arm.location = loc; arm.rotation_euler = (0, 0, math.radians(rot_z))
    if os.environ.get("HAIR_REFINE", "1") == "1": refine_hair(body)
    improve_character_materials(body)
    if os.environ.get("HAIR_STRANDS", "1") == "1": add_hair_strands(body, arm)
    return arm, body


VRM_BONES = {"J_Bip_C_Hips": "Hips", "J_Bip_C_Spine": "Spine", "J_Bip_C_Chest": "Spine1", "J_Bip_C_UpperChest": "Spine2",
             "J_Bip_C_Neck": "Neck", "J_Bip_C_Head": "Head", "J_Adj_L_FaceEye": "LeftEye", "J_Adj_R_FaceEye": "RightEye"}
for _sd, _S in (("L", "Left"), ("R", "Right")):
    VRM_BONES.update({f"J_Bip_{_sd}_Shoulder": f"{_S}Shoulder", f"J_Bip_{_sd}_UpperArm": f"{_S}Arm", f"J_Bip_{_sd}_LowerArm": f"{_S}ForeArm",
                      f"J_Bip_{_sd}_Hand": f"{_S}Hand", f"J_Bip_{_sd}_UpperLeg": f"{_S}UpLeg", f"J_Bip_{_sd}_LowerLeg": f"{_S}Leg",
                      f"J_Bip_{_sd}_Foot": f"{_S}Foot", f"J_Bip_{_sd}_ToeBase": f"{_S}ToeBase"})
    for _f, _F in (("Index", "Index"), ("Middle", "Middle"), ("Ring", "Ring"), ("Little", "Pinky"), ("Thumb", "Thumb")):
        for _i in (1, 2, 3): VRM_BONES[f"J_Bip_{_sd}_{_f}{_i}"] = f"{_S}Hand{_F}{_i}"


OLD_HAND_ROLL = {"LeftHand": (-0.043, -0.111, 0.993), "LeftHandThumb1": (-0.648, 0.653, 0.391), "LeftHandThumb2": (0.375, -0.194, 0.906), "LeftHandThumb3": (0.277, 0.195, 0.941), "LeftHandIndex1": (-0.350, -0.021, 0.936), "LeftHandIndex2": (-0.166, 0.162, 0.973), "LeftHandIndex3": (-0.089, 0.080, 0.993), "LeftHandMiddle1": (-0.232, 0.233, 0.944), "LeftHandMiddle2": (-0.086, -0.011, 0.996), "LeftHandMiddle3": (-0.064, 0.089, 0.994), "LeftHandRing1": (-0.139, 0.364, 0.921), "LeftHandRing2": (-0.078, -0.023, 0.997), "LeftHandRing3": (-0.032, 0.088, 0.996), "LeftHandPinky1": (-0.116, 0.495, 0.861), "LeftHandPinky2": (-0.057, -0.017, 0.998), "LeftHandPinky3": (0.009, 0.020, 1.000), "RightHand": (0.043, -0.111, 0.993), "RightHandThumb1": (0.648, 0.653, 0.391), "RightHandThumb2": (-0.375, -0.194, 0.906), "RightHandThumb3": (-0.277, 0.195, 0.941), "RightHandIndex1": (0.350, -0.021, 0.936), "RightHandIndex2": (0.166, 0.162, 0.973), "RightHandIndex3": (0.089, 0.080, 0.993), "RightHandMiddle1": (0.232, 0.233, 0.944), "RightHandMiddle2": (0.086, -0.011, 0.996), "RightHandMiddle3": (0.064, 0.089, 0.994), "RightHandRing1": (0.139, 0.364, 0.921), "RightHandRing2": (0.078, -0.023, 0.997), "RightHandRing3": (0.032, 0.088, 0.996), "RightHandPinky1": (0.116, 0.495, 0.861), "RightHandPinky2": (0.057, -0.017, 0.998), "RightHandPinky3": (-0.009, 0.020, 1.000)}


def _aim_vrm_bones(arm):
    """v6: the glTF importer points every VRM bone up (+Z), so a limb's Y axis is not along the limb and posing by
    direction (pose_world) or by local axes (fingers, eyes) went wrong (arms stayed in the T-pose). Aim each bone at
    its child and give it the old rig's roll: Z forward for spine, head, arms and legs; Z to the palm for hands and
    fingers (so +X curls them); eyes look forward (Y) with Z up. Edit mode, before any posing; weights are unchanged."""
    E = arm.data.edit_bones; inv = arm.matrix_world.to_3x3().inverted()
    W = lambda v: inv @ Vector(v)
    for e in E: e.use_connect = False
    def aim(b, c=None, d=None, z=(0, -1, 0)):
        e = E.get(b)
        if not e: return
        if c and E.get(c): tl = E[c].head.copy()
        elif d is not None: tl = e.head + W(d)
        else: return
        if (tl - e.head).length < 1e-4: return
        e.tail = tl; e.align_roll(W(z))
    aim("Hips", "Spine"); aim("Spine", "Spine1"); aim("Spine1", "Spine2"); aim("Spine2", "Neck"); aim("Neck", "Head"); aim("Head", "HeadTop_End")
    for S in ("Left", "Right"):
        aim(f"{S}Shoulder", f"{S}Arm"); aim(f"{S}Arm", f"{S}ForeArm"); aim(f"{S}ForeArm", f"{S}Hand", z=(0, 0, -1) if False else (0, -1, 0))
        aim(f"{S}Hand", f"{S}HandMiddle1", z=(0, 0, -1))
        for F in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
            for i in (1, 2):
                aim(f"{S}Hand{F}{i}", f"{S}Hand{F}{i+1}", z=(0, 0, -1))
            e2, e3 = E.get(f"{S}Hand{F}2"), E.get(f"{S}Hand{F}3")
            if e2 and e3:
                aim(f"{S}Hand{F}3", d=tuple(arm.matrix_world.to_3x3() @ ((e3.head - e2.head) * 0.8)), z=(0, 0, -1))
        aim(f"{S}UpLeg", f"{S}Leg"); aim(f"{S}Leg", f"{S}Foot")
        aim(f"{S}Foot", f"{S}ToeBase", z=(0, 0, 1)); aim(f"{S}ToeBase", d=(0, -0.05, 0), z=(0, 0, 1))
        aim(f"{S}Eye", d=(0, -0.02, 0), z=(0, 0, 1))
    # v6b: hands and fingers take the old rig's roll relative to their parent (Z of each bone in its parent's frame,
    # measured on dreamer_v2), so every hand pose written for the old rig bends the wrist and curls the fingers the
    # same way here (with Z to the palm the wrists and fingers bent sideways)
    for b, v in OLD_HAND_ROLL.items():
        e = E.get(b)
        if e and e.parent: e.align_roll(e.parent.matrix.to_3x3() @ Vector(v))


def _refine_heroine(body):
    """v6b, her geometry: (1) long side hair that hung through her arms when they rest at her sides is laid a few cm
    further back below the shoulders (front strands on the chest stay); (2) irises 10% smaller in their whites, less
    doll-like. Every shape key gets the same offset, so expressions still work."""
    me = body.data; mats = [m.name if m else "" for m in me.materials]
    hair = {i for i, n in enumerate(mats) if n in ("Hair", "Hair back", "Hair_00_HAIR", "HairBack_00_HAIR")}; iris = {i for i, n in enumerate(mats) if n in ("Eyes", "Eye highlight", "EyeIris_00_EYE", "EyeHighlight_00_EYE")}
    hv, iv = set(), set()
    for p in me.polygons:
        if p.material_index in hair: hv.update(p.vertices)
        elif p.material_index in iris: iv.update(p.vertices)
    delta = {}
    for i in hv:
        c = me.vertices[i].co; ax = abs(c.x)
        if c.z < 1.32 and ax > 0.115:
            w = min(1.0, (1.32 - c.z) / 0.10) * min(1.0, (ax - 0.115) / 0.04)
            delta[i] = Vector((0.0, 0.05 * w, 0.0))
    for sd in (1, -1):
        vs = [i for i in iv if me.vertices[i].co.x * sd > 0]
        if not vs: continue
        ctr = sum((me.vertices[i].co for i in vs), Vector()) / len(vs)
        for i in vs:
            d = me.vertices[i].co - ctr; delta[i] = Vector((d.x * -0.10, 0.0, d.z * -0.10))
    blocks = me.shape_keys.key_blocks if me.shape_keys else []
    for i, dv in delta.items():
        me.vertices[i].co += dv
        for kb in blocks: kb.data[i].co += dv
    print("HEROINE refined:", len(delta), "verts", flush=True)


def _bind_cloth_to_body(body):
    """v6: the tee's wide sleeves hang on spring bones (J_Sec) that only a VRM runtime moves, so posed arms left the
    sleeves standing out like wings. Give every cloth vertex the skin's weights (inverse-distance blend of its 6
    nearest body-skin vertices): the tee follows her arms and torso as a fitted garment."""
    from mathutils import kdtree
    me = body.data
    ci = {i for i, m in enumerate(me.materials) if m and m.name in ("Tops_01_CLOTH", "Bottoms_01_CLOTH", "Outfit", "Shorts")}
    si = {i for i, m in enumerate(me.materials) if m and m.name in ("Body_00_SKIN", "Skin")}
    cv, sv = set(), set()
    for p in me.polygons:
        if p.material_index in ci: cv.update(p.vertices)
        elif p.material_index in si: sv.update(p.vertices)
    sv -= cv
    if not cv or not sv: return
    kd = kdtree.KDTree(len(sv))
    for i in sv: kd.insert(me.vertices[i].co, i)
    kd.balance()
    gn = {g.index: g.name for g in body.vertex_groups}
    sw = {i: [(gn[g.group], g.weight) for g in me.vertices[i].groups if g.weight > 1e-4 and not gn[g.group].startswith("J_Sec")] for i in sv}
    for i in cv:
        acc = {}; tot = 0.0
        for _, j, d in kd.find_n(me.vertices[i].co, 6):
            w = 1.0 / max(d, 1e-4) ** 2; tot += w
            for g, x in sw[j]: acc[g] = acc.get(g, 0.0) + w * x
        if not acc: continue
        for g in me.vertices[i].groups: body.vertex_groups[g.group].remove([i])
        for g, x in acc.items(): (body.vertex_groups.get(g) or body.vertex_groups.new(name=g)).add([i], x / tot, "REPLACE")
    print("HEROINE cloth bound to body:", len(cv), "verts", flush=True)


def adapt_vrm(new, arm):
    """v6: the VRM heroine in the old character's terms, so every scene's acting works unchanged: body, face and hair
    joined into one mesh (face expressions kept), bones renamed (vertex groups follow), a HeadTop_End bone added,
    materials renamed to the roles the scenes look for (Skin, Outfit, Hair, Eyes...)."""
    meshes = [o for o in new if o.type == "MESH" and o.name.split(".")[0] in ("Body", "Face", "Hair")]
    for o in meshes: o.hide_render = False; o.hide_viewport = False; o.hide_set(False)
    for o in new:
        if o.type == "MESH" and o not in meshes: o.hide_render = True; o.hide_viewport = True
    face = next(o for o in meshes if o.name.split(".")[0] == "Face")
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = face; bpy.ops.object.join()
    body = face; body.name = "heroine"
    top = next((o for o in bpy.data.objects if o.name.startswith("J_Bip_C_Head_end")), None)
    top_w = top.matrix_world.translation.copy() if top else None
    for b in arm.data.bones:
        if b.name in VRM_BONES: b.name = VRM_BONES[b.name]
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
    eh = arm.data.edit_bones["Head"]; inv = arm.matrix_world.inverted()
    t = inv @ top_w if top_w is not None else eh.tail + (eh.tail - eh.head)
    nb = arm.data.edit_bones.new("HeadTop_End"); nb.head = t; nb.tail = t + Vector((0, 0, 0.03)); nb.parent = eh
    _aim_vrm_bones(arm)
    bpy.ops.object.mode_set(mode="OBJECT")
    _bind_cloth_to_body(body)
    _refine_heroine(body)
    ren = {"Body_00_SKIN": "Skin", "Face_00_SKIN": "Skin face", "Tops_01_CLOTH": "Outfit", "Bottoms_01_CLOTH": "Shorts", "Shoes_01_CLOTH": "Shoes",
           "Hair_00_HAIR": "Hair", "HairBack_00_HAIR": "Hair back", "EyeIris_00_EYE": "Eyes", "EyeWhite_00_EYE": "Eye white",
           "EyeHighlight_00_EYE": "Eye highlight", "FaceEyeline_00_FACE": "Eyelashes", "FaceBrow_00_FACE": "Eyebrows", "FaceMouth_00_FACE": "Mouth"}
    for m in body.data.materials:
        if m and m.name in ren: m.name = ren[m.name]
    # v6c: strands only over the head (within ~15 cm of the skull's centre); on the long locks they clumped into
    # rope-like braids, the cards alone read as smooth hair there
    hc0 = Vector((0.0, 0.01, 1.47)); vals = []
    for v in body.data.vertices:
        d = (v.co - hc0).length; x = min(1.0, max(0.0, (0.17 - d) / 0.04)); vals.append(x * x * (3 - 2 * x))
    at = body.data.attributes.new("hairline", "FLOAT", "POINT"); at.data.foreach_set("value", vals)
    print("HEROINE adapted:", len(body.data.vertices), "verts,", len(body.data.shape_keys.key_blocks) if body.data.shape_keys else 0, "expressions", flush=True)
    return arm, body


def anime_materials(body):
    """v6: from MToon (flat toon) to Cycles: the painted textures stay (her identity), the shading becomes physical."""
    for m in body.data.materials:
        if not m: continue
        m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
        tex = next((n for n in N if n.type == "TEX_IMAGE" and n.image and not any(k in n.image.name.lower() for k in ("normal", "_nm"))), None)
        out = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None) or N.new("ShaderNodeOutputMaterial")
        for n in list(N):
            if n not in (tex, out): N.remove(n)
        P = N.new("ShaderNodeBsdfPrincipled"); L.new(P.outputs[0], out.inputs["Surface"])
        n = m.name.lower()
        if tex:
            tex.interpolation = "Cubic"; col = tex.outputs["Color"]
            if n == "eyes":                   # dark, expressive irises
                dk = N.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs["Factor"].default_value = 1.0
                dk.inputs["B"].default_value = (0.62, 0.58, 0.58, 1); L.new(col, dk.inputs["A"]); col = dk.outputs["Result"]
            if n.startswith("skin"):          # the toon skin is painted near white for flat shading: warm it to a living tone
                mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
                mx.inputs["B"].default_value = (0.86, 0.68, 0.58, 1); L.new(col, mx.inputs["A"]); col = mx.outputs["Result"]
                tcs = N.new("ShaderNodeTexCoord"); sn = N.new("ShaderNodeTexNoise"); sn.inputs["Scale"].default_value = 160.0; sn.inputs["Detail"].default_value = 3.0
                L.new(tcs.outputs["Object"], sn.inputs["Vector"]); sr = N.new("ShaderNodeMapRange"); sr.inputs["To Min"].default_value = 0.94; sr.inputs["To Max"].default_value = 1.04
                L.new(sn.outputs["Fac"], sr.inputs["Value"]); mv = N.new("ShaderNodeMix"); mv.data_type = "RGBA"; mv.blend_type = "MULTIPLY"; mv.inputs["Factor"].default_value = 1.0
                cs = N.new("ShaderNodeCombineXYZ"); L.new(sr.outputs["Result"], cs.inputs["X"]); L.new(sr.outputs["Result"], cs.inputs["Y"]); L.new(sr.outputs["Result"], cs.inputs["Z"])
                L.new(col, mv.inputs["A"]); L.new(cs.outputs[0], mv.inputs["B"]); col = mv.outputs["Result"]      # faint mottling: skin, not plastic
            L.new(col, P.inputs["Base Color"])
            if not (n.startswith("skin") or n in ("outfit", "shorts", "shoes", "eye white")): L.new(tex.outputs["Alpha"], P.inputs["Alpha"])
        try: m.blend_method = "HASHED"
        except Exception: pass
        if n.startswith("skin"):
            P.inputs["Subsurface Weight"].default_value = 0.35; P.inputs["Subsurface Radius"].default_value = (1.0, 0.40, 0.25)
            P.inputs["Subsurface Scale"].default_value = 0.010; P.inputs["Roughness"].default_value = 0.52
            P.inputs["Specular IOR Level"].default_value = 0.30; P.inputs["Sheen Weight"].default_value = 0.10
            bmp = N.new("ShaderNodeTexNoise"); bmp.inputs["Scale"].default_value = 900.0; bmp.inputs["Detail"].default_value = 2.0
            bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.04; bu.inputs["Distance"].default_value = 0.0004
            L.new(bmp.outputs["Fac"], bu.inputs["Height"]); L.new(bu.outputs["Normal"], P.inputs["Normal"])     # fine skin, no pores
        elif n.startswith("hair"):
            P.inputs["Roughness"].default_value = 0.32; P.inputs["Specular IOR Level"].default_value = 0.45
            P.inputs["Sheen Weight"].default_value = 0.45; P.inputs["Sheen Roughness"].default_value = 0.3
            P.inputs["Coat Weight"].default_value = 0.15; P.inputs["Coat Roughness"].default_value = 0.25
            tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (420.0, 420.0, 3.0)
            nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; nz.inputs["Detail"].default_value = 1.0
            L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
            bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.08; L.new(nz.outputs["Fac"], bu.inputs["Height"]); L.new(bu.outputs["Normal"], P.inputs["Normal"])   # strand grooves
            if tex:                           # strand-to-strand tone so the cards read as hair, not clay
                vr = N.new("ShaderNodeMix"); vr.data_type = "RGBA"; vr.blend_type = "MULTIPLY"
                rp = N.new("ShaderNodeMapRange"); rp.inputs["To Min"].default_value = 0.72; rp.inputs["To Max"].default_value = 1.08
                L.new(nz.outputs["Fac"], rp.inputs["Value"]); vr.inputs["Factor"].default_value = 1.0
                L.new(tex.outputs["Color"], vr.inputs["A"]); cc = N.new("ShaderNodeCombineXYZ")
                for k in ("X", "Y", "Z"): L.new(rp.outputs["Result"], cc.inputs[k])
                L.new(cc.outputs[0], vr.inputs["B"])
                ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.035; ao.samples = 8
                ar = N.new("ShaderNodeMapRange"); ar.inputs["To Min"].default_value = 0.35; ar.inputs["To Max"].default_value = 1.0
                L.new(ao.outputs["AO"], ar.inputs["Value"]); am = N.new("ShaderNodeMix"); am.data_type = "RGBA"; am.blend_type = "MULTIPLY"; am.inputs["Factor"].default_value = 1.0
                ac = N.new("ShaderNodeCombineXYZ")
                for k in ("X", "Y", "Z"): L.new(ar.outputs["Result"], ac.inputs[k])
                L.new(vr.outputs["Result"], am.inputs["A"]); L.new(ac.outputs[0], am.inputs["B"])
                dh = N.new("ShaderNodeMix"); dh.data_type = "RGBA"; dh.blend_type = "MULTIPLY"; dh.inputs["Factor"].default_value = 1.0
                dh.inputs["B"].default_value = (0.55, 0.50, 0.50, 1); L.new(am.outputs["Result"], dh.inputs["A"])
                L.new(dh.outputs["Result"], P.inputs["Base Color"])      # darker hair, shadowed between the layers
            P.inputs["Coat Weight"].default_value = 0.0
        elif n == "eyes" or n == "eye white":
            P.inputs["Roughness"].default_value = 0.45; P.inputs["Coat Weight"].default_value = 0.35; P.inputs["Coat Roughness"].default_value = 0.03
            P.inputs["Coat IOR"].default_value = 1.38                                            # a wet cornea over the painted iris
            if tex and n == "eyes":           # both irises keep their colour whichever way the light falls
                L.new(tex.outputs["Color"], P.inputs["Emission Color"]); P.inputs["Emission Strength"].default_value = 0.18
        elif n == "eye highlight":
            em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.6; tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
            if tex: L.new(tex.outputs["Color"], em.inputs["Color"]); L.new(tex.outputs["Alpha"], mx.inputs["Fac"])
            L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
        elif n in ("eyelashes", "eyebrows", "mouth"):
            P.inputs["Roughness"].default_value = 0.6 if n != "mouth" else 0.35
        elif n in ("outfit", "shorts", "shoes"):
            P.inputs["Roughness"].default_value = 0.85; P.inputs["Sheen Weight"].default_value = 0.5; P.inputs["Specular IOR Level"].default_value = 0.2
            tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1400.0; wv.inputs["Distortion"].default_value = 1.5
            L.new(tc.outputs["Object"], wv.inputs["Vector"])
            if os.environ.get("CLOTH_V7", "1") == "1":   # v7: fabric you can read at film size: soft creases, a visible weave, tonal variation
                if n == "shorts": wv.inputs["Scale"].default_value = 520.0; wv.bands_direction = "DIAGONAL"; P.inputs["Roughness"].default_value = 0.78; P.inputs["Sheen Weight"].default_value = 0.25   # a cotton twill
                else: wv.inputs["Scale"].default_value = 650.0; P.inputs["Sheen Weight"].default_value = 0.65; P.inputs["Sheen Roughness"].default_value = 0.45   # soft jersey
                fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 38.0; fn.inputs["Detail"].default_value = 6.0; fn.inputs["Distortion"].default_value = 0.6
                L.new(tc.outputs["Object"], fn.inputs["Vector"])
                ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.18; L.new(wv.outputs["Fac"], ad.inputs[0]); L.new(fn.outputs["Fac"], ad.inputs[2])
                bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.35; bu.inputs["Distance"].default_value = 0.004
                L.new(ad.outputs[0], bu.inputs["Height"]); L.new(bu.outputs["Normal"], P.inputs["Normal"])
                bc = P.inputs["Base Color"]
                if bc.is_linked:
                    src = bc.links[0].from_socket; vn = N.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 9.0; L.new(tc.outputs["Object"], vn.inputs["Vector"])
                    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.90; mr.inputs["To Max"].default_value = 1.06; L.new(vn.outputs["Fac"], mr.inputs["Value"])
                    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"; mx2.inputs["Factor"].default_value = 1.0
                    L.new(src, mx2.inputs["A"]); L.new(mr.outputs[0], mx2.inputs["B"]); L.new(mx2.outputs["Result"], bc)
            else:
                bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.12; L.new(wv.outputs["Fac"], bu.inputs["Height"]); L.new(bu.outputs["Normal"], P.inputs["Normal"])   # knit weave


def refine_hair(body):
    """v4b: the hair cards stood off the scalp like a hood (1 cm on the crown, 2-5 cm at the temples) and ended in a
    cut edge across the forehead. Pull the head part of the hair onto the scalp (keeping the layers' order), and write
    a 'hairline' value (0 at the front edge, 1 from 1.6 cm in) that the card alpha and the strand density follow, so
    the hair thins out into the forehead and temples as a real hairline does."""
    import bmesh
    from mathutils import kdtree
    me = body.data
    hi = next((i for i, m in enumerate(me.materials) if m and m.name.lower() == "hair"), None)
    si = next((i for i, m in enumerate(me.materials) if m and m.name.lower() == "skin"), None)
    if hi is None or si is None: return
    hv, sv = set(), set()
    for p in me.polygons: (hv if p.material_index == hi else sv if p.material_index == si else set()).update(p.vertices)
    sv -= hv
    kd = kdtree.KDTree(len(sv))
    for i in sv: kd.insert(me.vertices[i].co, i)
    kd.balance()
    delta = {}
    for i in hv:
        co = me.vertices[i].co; w = min(1.0, max(0.0, (co.z - 1.50) / 0.06))
        if w <= 0: continue
        p, _, d = kd.find(co)
        if d <= 0.0045: continue
        nd = 0.0045 + 0.55 * (d - 0.0045)
        delta[i] = (co - p) * ((nd / d - 1.0) * w)
    blocks = me.shape_keys.key_blocks if me.shape_keys else []
    for i, dv in delta.items():
        me.vertices[i].co += dv
        for kb in blocks: kb.data[i].co += dv
    # the front edge: boundary edges of the hair region on the face side, above the cheek
    bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
    edge_vs = set()
    for e in bm.edges:
        hf = [f for f in e.link_faces if f.material_index == hi]
        if len(hf) == 1:
            for v in e.verts:
                if v.co.z > 1.47 and v.co.y < -0.02 and kd.find(v.co)[2] < 0.010: edge_vs.add(v.index)
    bm.free()
    ek = kdtree.KDTree(max(1, len(edge_vs)))
    for i in edge_vs: ek.insert(me.vertices[i].co, i)
    ek.balance()
    at = me.attributes.get("hairline") or me.attributes.new("hairline", "FLOAT", "POINT")
    vals = [1.0] * len(me.vertices)
    if edge_vs:
        for i in hv:
            _, _, d = ek.find(me.vertices[i].co); x = min(1.0, d / 0.007); vals[i] = x * x * (3 - 2 * x)
    at.data.foreach_set("value", vals)
    # the scalp under the hair is dark, as on a real head, fading softly onto the forehead below the hairline
    from mathutils.bvhtree import BVHTree
    hp = [p for p in me.polygons if p.material_index == hi]
    bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in hp])
    cov = {}
    for i in sv:
        v = me.vertices[i]
        if v.co.z < 1.46: continue
        hit = bvh.ray_cast(v.co + v.normal * 0.0005, v.normal, 0.06)
        cov[i] = 1.0 if hit[0] is not None else 0.0
    nb = {}
    for e in me.edges:
        a_, b_ = e.vertices
        if a_ in cov and b_ in cov: nb.setdefault(a_, []).append(b_); nb.setdefault(b_, []).append(a_)
    for _ in range(4):                              # a soft edge, a few millimetres
        cov = {i: 0.5 * c + 0.5 * (sum(cov[j] for j in nb.get(i, [])) / max(1, len(nb.get(i, [])))) for i, c in cov.items()}
    sc = me.attributes.get("scalp") or me.attributes.new("scalp", "FLOAT", "POINT")
    sv_ = [0.0] * len(me.vertices)
    for i, c in cov.items(): sv_[i] = c
    sc.data.foreach_set("value", sv_)
    print(f"HAIR refine: {len(delta)} verts pulled to the scalp, {len(edge_vs)} hairline edge verts, {sum(1 for c in cov.values() if c > 0.5)} scalp verts", flush=True)


def add_hair_strands(body, arm, density=float(os.environ.get("HAIR_DENSITY", "320000")), length=0.034):
    """v3: real hair. The model's hair is a few textured cards; on camera they read as flat paper ribbons with a jagged
    outline. Geometry nodes grow short curve strands over the card surfaces, laid along the direction the hair falls
    (gravity projected onto the surface), lifted a little and jittered, so the hair has depth, fine strands and a soft
    outline. Rendered as Cycles curves with the Principled Hair BSDF. Runs after the armature, so it follows the pose."""
    hi = next((i for i, m in enumerate(body.data.materials) if m and m.name.lower() == "hair"), None)
    if hi is None: return
    hm = bpy.data.materials.new("hair_strands"); hm.use_nodes = True; nt = hm.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.parametrization = "MELANIN"
    hb.inputs["Melanin"].default_value = float(os.environ.get("STRAND_MEL", "0.74")); hb.inputs["Melanin Redness"].default_value = float(os.environ.get("STRAND_RED", "0.42"))   # v7: was 0.88 (near black over the brown cards: the strands read as scratches)
    hb.inputs["Roughness"].default_value = 0.28; hb.inputs["Radial Roughness"].default_value = 0.35
    hb.inputs["Random Roughness"].default_value = 0.2; hb.inputs["Random Color"].default_value = 0.08
    nt.links.new(hb.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    cd = bpy.data.hair_curves.new("hair_strands"); cd.materials.append(hm)
    hob = bpy.data.objects.new("hair_strands", cd); bpy.context.scene.collection.objects.link(hob)
    g = bpy.data.node_groups.new("hair_strands", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    g.is_modifier = True
    N = g.nodes; L = g.links.new
    go = N.new("NodeGroupOutput")
    gi = N.new("GeometryNodeObjectInfo"); gi.transform_space = "RELATIVE"; gi.inputs["Object"].default_value = body   # her posed body
    mi = N.new("GeometryNodeInputMaterialIndex"); eq = N.new("FunctionNodeCompare"); eq.data_type = "INT"; eq.operation = "EQUAL"; eq.inputs[3].default_value = hi
    L(mi.outputs[0], eq.inputs[2])
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.inputs["Density"].default_value = density; dist.inputs["Seed"].default_value = 7
    L(gi.outputs["Geometry"], dist.inputs["Mesh"]); L(eq.outputs[0], dist.inputs["Selection"])
    # flow: outward from the crown, then down (a parting at the top, falling at the sides), projected onto the surface
    bpy.context.view_layer.update()
    hc = (arm.matrix_world @ arm.pose.bones["Head"].head + arm.matrix_world @ arm.pose.bones["HeadTop_End"].head) / 2
    emp = bpy.data.objects.new("head_centre", None); bpy.context.scene.collection.objects.link(emp); emp.location = hc
    emp.parent = arm; emp.parent_type = "BONE"; emp.parent_bone = "Head"; bpy.context.view_layer.update()
    emp.matrix_world = Matrix.Translation(hc)
    ei = N.new("GeometryNodeObjectInfo"); ei.transform_space = "RELATIVE"; ei.inputs["Object"].default_value = emp
    pos = N.new("GeometryNodeInputPosition")
    rel = N.new("ShaderNodeVectorMath"); rel.operation = "SUBTRACT"; L(pos.outputs[0], rel.inputs[0]); L(ei.outputs["Location"], rel.inputs[1])
    flat = N.new("ShaderNodeVectorMath"); flat.operation = "MULTIPLY"; flat.inputs[1].default_value = (1.0, 1.0, 0.0); L(rel.outputs[0], flat.inputs[0])
    rn = N.new("ShaderNodeVectorMath"); rn.operation = "NORMALIZE"; L(flat.outputs[0], rn.inputs[0])
    dn = N.new("ShaderNodeVectorMath"); dn.operation = "ADD"; dn.inputs[1].default_value = (0.0, 0.0, -0.7); L(rn.outputs[0], dn.inputs[0])
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; L(dn.outputs[0], dot.inputs[0]); L(dist.outputs["Normal"], dot.inputs[1])
    sc_ = N.new("ShaderNodeVectorMath"); sc_.operation = "SCALE"; L(dist.outputs["Normal"], sc_.inputs[0]); L(dot.outputs["Value"], sc_.inputs["Scale"])
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; L(dn.outputs[0], sub.inputs[0]); L(sc_.outputs[0], sub.inputs[1])
    rj = N.new("FunctionNodeRandomValue"); rj.data_type = "FLOAT_VECTOR"; rj.inputs["Min"].default_value = (-0.10, -0.10, -0.10); rj.inputs["Max"].default_value = (0.10, 0.10, 0.10)
    add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"; L(sub.outputs[0], add.inputs[0]); L(rj.outputs["Value"], add.inputs[1])
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L(add.outputs[0], nrm.inputs[0])
    al = N.new("FunctionNodeAlignEulerToVector"); al.axis = "Z"; L(nrm.outputs[0], al.inputs["Vector"])
    line = N.new("GeometryNodeCurvePrimitiveLine"); line.inputs["End"].default_value = (0.0, 0.0, length)
    rs = N.new("GeometryNodeResampleCurve"); rs.inputs["Count"].default_value = 4; L(line.outputs[0], rs.inputs["Curve"])
    rl = N.new("FunctionNodeRandomValue"); rl.data_type = "FLOAT"; rl.inputs[2].default_value = 0.6; rl.inputs[3].default_value = 1.4
    # v4b: fewer strands toward the hairline (the 'hairline' value travels from the mesh to the points)
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "hairline"
    rk = N.new("FunctionNodeRandomValue"); rk.data_type = "FLOAT"; rk.inputs["Seed"].default_value = 11
    gt = N.new("FunctionNodeCompare"); gt.data_type = "FLOAT"; gt.operation = "GREATER_THAN"; L(rk.outputs[1], gt.inputs[0]); L(na.outputs["Attribute"], gt.inputs[1])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "POINT"; L(dist.outputs["Points"], dl.inputs["Geometry"])
    inst = N.new("GeometryNodeInstanceOnPoints"); L(dl.outputs[0], inst.inputs["Points"]); L(rs.outputs[0], inst.inputs["Instance"])
    L(al.outputs[0], inst.inputs["Rotation"]); L(rl.outputs[1], inst.inputs["Scale"])
    real = N.new("GeometryNodeRealizeInstances"); L(inst.outputs[0], real.inputs[0])
    # no strands at the crown's whorl, where their direction is undefined and they stood up as bright frizz
    fl = N.new("ShaderNodeVectorMath"); fl.operation = "LENGTH"; L(flat.outputs[0], fl.inputs[0])
    lt = N.new("FunctionNodeCompare"); lt.data_type = "FLOAT"; lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.032; L(fl.outputs["Value"], lt.inputs[0])
    orr = N.new("FunctionNodeBooleanMath"); orr.operation = "OR"; L(gt.outputs[0], orr.inputs[0]); L(lt.outputs[0], orr.inputs[1])
    sxz = N.new("ShaderNodeSeparateXYZ"); L(dist.outputs["Normal"], sxz.inputs[0])
    up_ = N.new("FunctionNodeCompare"); up_.data_type = "FLOAT"; up_.operation = "GREATER_THAN"; up_.inputs[1].default_value = 0.55; L(sxz.outputs["Z"], up_.inputs[0])
    or2 = N.new("FunctionNodeBooleanMath"); or2.operation = "OR"; L(orr.outputs[0], or2.inputs[0]); L(up_.outputs[0], or2.inputs[1])
    L(or2.outputs[0], dl.inputs["Selection"])          # and none on the top of the head, where the cards alone read cleanly
    # every strand point snaps onto the hair surface (so nothing spikes off the head or falls over her face),
    # then lifts a little off it, varying, for depth
    sep = N.new("GeometryNodeSeparateGeometry"); sep.domain = "FACE"; L(gi.outputs["Geometry"], sep.inputs["Geometry"]); L(eq.outputs[0], sep.inputs["Selection"])
    prox = N.new("GeometryNodeProximity"); prox.target_element = "FACES"; L(sep.outputs["Selection"], prox.inputs[0])
    ro = N.new("FunctionNodeRandomValue"); ro.data_type = "FLOAT_VECTOR"; ro.inputs["Min"].default_value = (-0.0016, -0.0016, -0.0016); ro.inputs["Max"].default_value = (0.0016, 0.0016, 0.0016)
    ofs = N.new("ShaderNodeVectorMath"); ofs.operation = "ADD"; L(prox.outputs["Position"], ofs.inputs[0]); L(ro.outputs["Value"], ofs.inputs[1])
    so = N.new("GeometryNodeSetPosition"); L(real.outputs[0], so.inputs["Geometry"]); L(ofs.outputs[0], so.inputs["Position"])
    sp = N.new("GeometryNodeSplineParameter")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.00032; mr.inputs["To Max"].default_value = 0.00010; L(sp.outputs["Factor"], mr.inputs["Value"])
    rad = N.new("GeometryNodeSetCurveRadius"); L(so.outputs[0], rad.inputs["Curve"]); L(mr.outputs["Result"], rad.inputs["Radius"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = hm; L(rad.outputs[0], sm.inputs["Geometry"])
    L(sm.outputs[0], go.inputs[0])
    mod = hob.modifiers.new("hair_strands", "NODES"); mod.node_group = g
    # the cards stay underneath as the hair's mass, darker so the strands carry the look
    hmat = body.data.materials[hi]; P = next(n for n in hmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    P.inputs["Roughness"].default_value = 0.6


def _dark_scalp(m, P):
    """v4b: skin under the hair takes the hair's dark colour (the 'scalp' value from refine_hair)."""
    nt = m.node_tree; L = nt.links
    if not P.inputs["Base Color"].links: return
    src = P.inputs["Base Color"].links[0].from_socket
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "scalp"; at.attribute_type = "GEOMETRY"
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MIX"; mx.inputs["Color2"].default_value = (0.018, 0.013, 0.011, 1.0)
    f = nt.nodes.new("ShaderNodeMath"); f.operation = "MULTIPLY"; f.inputs[1].default_value = 0.95; L.new(at.outputs["Fac"], f.inputs[0])
    L.new(f.outputs["Value"], mx.inputs["Fac"]); L.new(src, mx.inputs["Color1"]); L.new(mx.outputs["Color"], P.inputs["Base Color"])


def improve_character_materials(body):
    """Make skin read as skin in Cycles: subsurface, slight sheen-free roughness; soften hair and cloth."""
    for m in body.data.materials:
        if not m or not m.use_nodes: continue
        P = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not P: continue
        n = m.name.lower()
        if n.startswith("skin") and "detail" not in n:
            _dark_scalp(m, P)
            P.inputs["Subsurface Weight"].default_value = 0.25
            P.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3); P.inputs["Subsurface Scale"].default_value = 0.008
            P.inputs["Roughness"].default_value = 0.48; P.inputs["Specular IOR Level"].default_value = 0.45
        elif n == "outfit":
            P.inputs["Roughness"].default_value = 0.9; P.inputs["Sheen Weight"].default_value = 0.4
            P.inputs["Specular IOR Level"].default_value = 0.2
        elif n == "hair":
            P.inputs["Roughness"].default_value = 0.42; P.inputs["Specular IOR Level"].default_value = 0.35
            _soft_hair(m, P)
        elif n == "eyes":
            P.inputs["Roughness"].default_value = 0.05; P.inputs["Coat Weight"].default_value = 1.0


def _soft_hair(m, P):
    """v3: the hair cards' alpha was a hard cutout (alpha < 0.5), which drew a jagged, paper-cut outline. Use the
    texture's own soft strand alpha (cubic filtered), strand-direction sheen and a little translucency instead."""
    nt = m.node_tree; L = nt.links
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE"); tex.interpolation = "Cubic"
    for l in list(P.inputs["Alpha"].links): L.remove(l)
    ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = 0.08; ramp.inputs["From Max"].default_value = 0.75
    L.new(tex.outputs["Alpha"], ramp.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 0.8
    L.new(ramp.outputs["Result"], pw.inputs[0])
    hl = nt.nodes.new("ShaderNodeAttribute"); hl.attribute_name = "hairline"; hl.attribute_type = "GEOMETRY"
    hl2 = nt.nodes.new("ShaderNodeMath"); hl2.operation = "MAXIMUM"; hl2.inputs[1].default_value = 0.0
    L.new(hl.outputs["Fac"], hl2.inputs[0])
    am = nt.nodes.new("ShaderNodeMath"); am.operation = "MULTIPLY"; L.new(pw.outputs["Value"], am.inputs[0]); L.new(hl2.outputs["Value"], am.inputs[1])
    L.new(am.outputs["Value"], P.inputs["Alpha"])          # v4b: the hair thins out at the very edge (7 mm)
    # strands: fine streaks along the hair (it hangs mostly downward) vary the colour and the roughness
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (90.0, 90.0, 4.0)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs["Fac"].default_value = 0.35
    src = P.inputs["Base Color"].links[0].from_socket
    L.new(src, mul.inputs["Color1"]); L.new(nz.outputs["Color"], mul.inputs["Color2"]); L.new(mul.outputs["Color"], P.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.30; rr.inputs["To Max"].default_value = 0.55
    L.new(nz.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], P.inputs["Roughness"])
    P.inputs["Sheen Weight"].default_value = 0.35; P.inputs["Sheen Roughness"].default_value = 0.35
    P.inputs["Subsurface Weight"].default_value = 0.05
    try: m.blend_method = "HASHED"
    except Exception: pass


# v6: the acting asks for ARKit-style expression names; the heroine's face has VRM expressions. Each name maps to
# one or more of hers with a weight (small values stay small, so expressions stay natural)
VRM_SHAPES = {
    "eyeBlinkLeft": [("Fcl_EYE_Close_L", 1.0)], "eyeBlinkRight": [("Fcl_EYE_Close_R", 1.0)],
    "eyeWideLeft": [("Fcl_EYE_Surprised", 0.30)], "eyeWideRight": [("Fcl_EYE_Surprised", 0.30)],
    "eyeSquintLeft": [("Fcl_EYE_Fun", 0.30)], "eyeSquintRight": [("Fcl_EYE_Fun", 0.30)],
    "browInnerUp": [("Fcl_BRW_Surprised", 0.8)], "mouthSmile": [("Fcl_MTH_Fun", 0.9)],
    "jawOpen": [("Fcl_MTH_A", 0.7)], "mouthClose": [("Fcl_MTH_Close", 1.0)],
}


def shape(body, key, value):
    sk = body.data.shape_keys
    if not sk: return
    if key in sk.key_blocks: sk.key_blocks[key].value = value; return
    for vk, w in VRM_SHAPES.get(key, []):
        kb = sk.key_blocks.get("Face_Blendshape." + vk) or sk.key_blocks.get(vk)
        if kb is not None: kb.value = min(1.0, max(0.0, value * w))


def pose_world(arm, bone, direction, up=None):
    """Point a pose bone's Y axis along a world direction (keeps the bone head in place).
    `up` optionally sets where the bone's Z axis should face (controls twist)."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]; mw = arm.matrix_world
    head_w = mw @ pb.head
    y = Vector(direction).normalized()
    cur_z = (mw.to_3x3() @ pb.matrix.to_3x3()).col[2].normalized()
    z_hint = Vector(up).normalized() if up else cur_z
    x = y.cross(z_hint).normalized(); z = x.cross(y).normalized()
    rot_w = Matrix((x, y, z)).transposed()
    m_world = rot_w.to_4x4(); m_world.translation = head_w
    pb.matrix = mw.inverted() @ m_world
    bpy.context.view_layer.update()


def bone_head(arm, bone):
    bpy.context.view_layer.update(); return arm.matrix_world @ arm.pose.bones[bone].head


def bone_tail(arm, bone):
    bpy.context.view_layer.update(); return arm.matrix_world @ arm.pose.bones[bone].tail


def curl_fingers(arm, side, amount=0.3, thumb=0.2):
    """Relax fingers by rotating each phalanx about its local X axis."""
    for f in ("Index", "Middle", "Ring", "Pinky"):
        for i in (1, 2, 3):
            pb = arm.pose.bones.get(f"{side}Hand{f}{i}")
            if pb: pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(amount * 60 * (1.2 if i > 1 else 0.8)), 0, 0)
    for i in (1, 2, 3):
        pb = arm.pose.bones.get(f"{side}HandThumb{i}")
        if pb: pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(thumb * 40), 0, 0)
    bpy.context.view_layer.update()


def sleepwear(body, color=(0.36, 0.37, 0.40)):
    """Replace the exported outfit's printed texture with plain heather-grey cotton jersey (no logo)."""
    jersey = pbr("jersey", "cotton_jersey", scale=9.0, tint=(1.0, 1.0, 1.0), sat=0.0, val=1.0, bump=0.6)
    P = jersey.node_tree.nodes["Principled BSDF"]
    for l in list(P.inputs["Base Color"].links): jersey.node_tree.links.remove(l)
    P.inputs["Base Color"].default_value = (*color, 1); P.inputs["Sheen Weight"].default_value = 0.5
    P.inputs["Sheen Tint"].default_value = (0.8, 0.82, 0.9, 1); P.inputs["Specular IOR Level"].default_value = 0.2
    if os.environ.get("CLOTH_V7", "1") == "1":   # v7: soft creases and a slightly uneven dye, so the tee reads as cloth at film size
        N = jersey.node_tree.nodes; L = jersey.node_tree.links
        tc = N.new("ShaderNodeTexCoord"); fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = float(os.environ.get("FOLD_SCALE", "4"))
        fn.inputs["Detail"].default_value = float(os.environ.get("FOLD_DET", "1.5")); fn.inputs["Distortion"].default_value = 0.3; L.new(tc.outputs["Object"], fn.inputs["Vector"])
        if os.environ.get("FOLD_DRAPE", "1") == "1":   # gravity folds: soft vertical waves, a little irregular
            fn = N.new("ShaderNodeTexWave"); fn.wave_type = "BANDS"; fn.bands_direction = "X"; fn.wave_profile = "SIN"
            fn.inputs["Scale"].default_value = float(os.environ.get("FOLD_SCALE", "3.2")); fn.inputs["Distortion"].default_value = 3.0; fn.inputs["Detail"].default_value = 1.5
            L.new(tc.outputs["Object"], fn.inputs["Vector"])
        bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = float(os.environ.get("FOLD_STR", "0.30")); bu.inputs["Distance"].default_value = 0.01
        L.new(fn.outputs["Fac"], bu.inputs["Height"])
        if P.inputs["Normal"].is_linked: L.new(P.inputs["Normal"].links[0].from_socket, bu.inputs["Normal"])
        L.new(bu.outputs["Normal"], P.inputs["Normal"])
        vn = N.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 6.0; L.new(tc.outputs["Object"], vn.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (color[0] * 0.86, color[1] * 0.86, color[2] * 0.88, 1); cr.color_ramp.elements[1].color = (color[0] * 1.08, color[1] * 1.08, color[2] * 1.08, 1)
        L.new(vn.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], P.inputs["Base Color"])
    for i, m in enumerate(body.data.materials):
        if m and m.name.lower() == "outfit": body.data.materials[i] = jersey


def in_view(cam, sx, sy, dist):
    """World point seen at frame position (sx, sy) in -1..1 (left..right, bottom..top) at `dist` metres from the camera."""
    bpy.context.view_layer.update()
    sc = bpy.context.scene; c = cam.data
    aspect = sc.render.resolution_x / sc.render.resolution_y
    tan_big = (c.sensor_width / 2) / c.lens
    tan_x, tan_y = (tan_big * aspect, tan_big) if aspect < 1 else (tan_big, tan_big / aspect)
    d_cam = Vector(((sx + 2 * c.shift_x / (aspect if aspect < 1 else 1)) * tan_x, (sy + 2 * c.shift_y) * tan_y, -1.0)).normalized()
    return cam.matrix_world @ (d_cam * dist)
