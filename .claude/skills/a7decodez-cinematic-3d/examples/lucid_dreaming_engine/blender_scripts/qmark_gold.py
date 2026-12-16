"""A golden 3D question mark for the opening (lands on "हो?", 4.28 s): rotates in, settles, a slow turn, on a
transparent film. Frames are composited by film/build_film.py (graphics layer "qmark")."""
import bpy, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1]; N = int(os.environ.get("QN", "51")); RES = int(os.environ.get("QRES", "640"))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = int(os.environ.get("QS", "48")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = RES, int(RES * 1.25); sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.view_settings.view_transform = "AgX"
cu = bpy.data.curves.new("q", "FONT"); cu.body = "?"; cu.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf")
cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.09; cu.bevel_depth = 0.022; cu.bevel_resolution = 4; cu.resolution_u = 24
q = bpy.data.objects.new("q", cu); bpy.context.collection.objects.link(q); q.rotation_euler = (math.radians(90), 0, 0)
m = bpy.data.materials.new("gold"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (1.0, 0.60, 0.19, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.16
cu.materials.append(m)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.03, 0.035, 0.08, 1); bg.inputs[1].default_value = 1.0
def area(loc, energy, col, size):
    l = bpy.data.lights.new("a", "AREA"); l.energy = energy; l.color = col; l.size = size; o = bpy.data.objects.new("a", l)
    bpy.context.collection.objects.link(o); o.location = loc; d = Vector((0, 0, 0)) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
area((1.6, -2.2, 1.6), 260, (1.0, 0.85, 0.65), 1.2)     # warm key
area((-2.0, -0.8, 0.6), 140, (0.55, 0.6, 1.0), 0.8)     # cool fill, the night
area((0.0, 2.0, 1.2), 320, (1.0, 0.9, 0.8), 0.5)        # rim from behind: the bright edge
area((0.0, -1.5, -1.6), 60, (1.0, 0.7, 0.4), 2.0)       # floor bounce
sb = bpy.data.meshes.new("sb"); sb.from_pydata([(-2.5, 0, -1.2), (2.5, 0, -1.2), (2.5, 0, 1.6), (-2.5, 0, 1.6)], [], [(0, 1, 2, 3)])
sbo = bpy.data.objects.new("softbox", sb); bpy.context.collection.objects.link(sbo); sbo.location = (0, -7.5, 0.6)
em = bpy.data.materials.new("sbm"); em.use_nodes = True; nt = em.node_tree; nt.nodes.clear()
e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1.0, 0.82, 0.58, 1); e.inputs[1].default_value = 3.2
gr = nt.nodes.new("ShaderNodeTexGradient"); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], gr.inputs[0])
mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; mx.inputs[1].default_value = 3.6; nt.links.new(gr.outputs[1], mx.inputs[0]); nt.links.new(mx.outputs[0], e.inputs[1])
o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); sb.materials.append(em)
sbo.visible_camera = False
cam = bpy.data.cameras.new("c"); cam.lens = 85; co = bpy.data.objects.new("c", cam); bpy.context.collection.objects.link(co)
co.location = (0, -3.1, 0.0); co.rotation_euler = (math.radians(90), 0, 0); sc.camera = co
def ease_out_back(x, s=1.4):
    x = max(0.0, min(1.0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
for i in range(int(os.environ.get("Q0", "0")), N):
    t = i / 30.0                                   # 0 = 4.05 s in the film
    e = ease_out_back(t / 0.42)
    yaw = -120 * (1 - e) + 14 * max(0.0, t - 0.42) / 1.3   # spins in, overshoots a hair, then a slow turn
    q.rotation_euler = (math.radians(90), 0, math.radians(yaw)); s = 0.62 + 0.38 * min(1.0, e); q.scale = (s, s, s)
    q.location = (0, 0, -0.25 * (1 - min(1.0, e)))
    sc.render.filepath = f"{OUT}/q{i:03d}.png"; bpy.ops.render.render(write_still=True)
print("QMARK DONE", N)
