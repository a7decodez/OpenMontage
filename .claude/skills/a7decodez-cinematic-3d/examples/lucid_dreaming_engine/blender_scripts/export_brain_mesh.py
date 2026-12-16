"""Exports the film's anatomical brain (lib_brain, displaced gyri) as a numpy mesh for film/brain3d.py, which renders
true 3D camera moves around it in seconds instead of Cycles hours. No rendering here.
Usage: blender -b --python blender/scripts/export_brain_mesh.py -- out.npz"""
import bpy, sys, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import reset
from lib_brain import build_brain

out = sys.argv[sys.argv.index("--") + 1]
reset()
objs, M = build_brain(Vector((0, 0, 0)), Matrix.Identity(3), 1.0)
dg = bpy.context.evaluated_depsgraph_get()
Vs, Bs, Fs, LM, PF, PART = [], [], [], [], [], []
off = 0
for pi, ob in enumerate(objs):
    me0 = ob.data
    base = np.zeros(len(me0.vertices) * 3, np.float32); me0.vertices.foreach_get("co", base)
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    v = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
    me.calc_loop_triangles()
    tri = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri)
    n = len(me.vertices)
    for nm, dst in (("lm", LM), ("pfc", PF)):
        a = me.attributes.get(nm)
        arr = np.zeros(n, np.float32)
        if a is not None: a.data.foreach_get("value", arr)
        dst.append(arr)
    Vs.append(v.reshape(-1, 3)); Bs.append(base.reshape(-1, 3) if len(base) == n * 3 else v.reshape(-1, 3))
    Fs.append(tri.reshape(-1, 3) + off); PART.append(np.full(n, pi, np.int8)); off += n
    print("OBJ", ob.name, n, len(tri) // 3)
    ev.to_mesh_clear()
np.savez_compressed(out, V=np.concatenate(Vs), B=np.concatenate(Bs), F=np.concatenate(Fs), lm=np.concatenate(LM),
                    pfc=np.concatenate(PF), part=np.concatenate(PART), names=np.array([o.name for o in objs]))
print("WROTE", out)
