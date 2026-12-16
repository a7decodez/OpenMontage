"""Bed pieces that have to read as real fabric: a sewn pillow that takes the weight of a head, and breathing.

make_pillow(): a pillow is two cotton panels sewn at the edge, so it is thin and pinched at the seam, full in the
middle, flatter underneath where it rests, with corner "ears" and a piped seam.
press_pillow(): presses the pillow's top panel down to the underside of whatever lies on it (the sleeper's
evaluated head and hair), spreads the dent softly through the fabric, raises a slight bulge around it and adds
the radial compression wrinkles a real pillowcase gets.
"""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector


def make_pillow(name, L, W, H, center, rot_z_deg, material, piping_mat=None, n=56, m=40):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    us = np.linspace(-1, 1, n); vs = np.linspace(-1, 1, m)
    rng = np.random.default_rng(len(name) * 7 + int(L * 100)); ph = rng.uniform(0, 6.28, 6)
    def fill(u, v):   # a soft loaf, not a block: rounded shoulders, uneven filling
        f = max(0.0, (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.55
        lump = 1 + 0.045 * math.sin(2.3 * u + ph[0]) * math.sin(1.9 * v + ph[1]) + 0.03 * math.sin(4.1 * u + 3.3 * v + ph[2])
        return f * lump
    def seam(u, v, f):  # the case gathers at the seam: little puckers running into the edge
        e = 1 - f
        return H * 0.035 * e * e * (math.sin(u * 23 + ph[3]) * (1 - abs(u)) + math.sin(v * 19 + ph[4]) * (1 - abs(v)))
    top = {}; bot = {}
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            f = fill(u, v); x = u * L / 2 * (1 - 0.04 * (1 - abs(v)) * f); y = v * W / 2 * (1 - 0.06 * (1 - abs(u)) * f)
            edge = i in (0, n - 1) or j in (0, m - 1)
            top[i, j] = bm.verts.new((x, y, H * 0.58 * f + (0 if edge else seam(u, v, f))))
            bot[i, j] = top[i, j] if edge else bm.verts.new((x, y, -H * 0.42 * f ** 0.45))
    for i in range(n - 1):
        for j in range(m - 1):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
            q = (bot[i, j + 1], bot[i + 1, j + 1], bot[i + 1, j], bot[i, j])
            if len(set(q)) == 4: bm.faces.new(q)
    uv = bm.loops.layers.uv.verify()
    for fc in bm.faces:
        for l in fc.loops: l[uv].uv = (l.vert.co.x * 1.6, l.vert.co.y * 1.6)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.location = center; ob.rotation_euler = (0, 0, math.radians(rot_z_deg))
    me.materials.append(material)
    for p in me.polygons: p.use_smooth = True
    if piping_mat is not None:   # the seam piping, along the pinched edge
        cu = bpy.data.curves.new(name + "_piping", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0045; cu.bevel_resolution = 3
        sp = cu.splines.new("POLY"); ring = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
        sp.points.add(len(ring) - 1)
        edge_pts = []
        for (i, j) in ring:
            u, v = us[i], vs[j]; edge_pts.append((u * L / 2, v * W / 2, 0.0))
        for k, p in enumerate(edge_pts): sp.points[k].co = (*p, 1)
        sp.use_cyclic_u = True
        pip = bpy.data.objects.new(name + "_piping", cu); bpy.context.scene.collection.objects.link(pip)
        pip.parent = ob; cu.materials.append(piping_mat)
    sub = ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return ob


def _gauss(a, sigma):
    """Separable Gaussian blur with numpy (Blender's Python has no SciPy)."""
    r = max(1, int(3 * sigma)); x = np.arange(-r, r + 1); k = np.exp(-x ** 2 / (2 * sigma ** 2)); k /= k.sum()
    a = np.apply_along_axis(lambda c: np.convolve(np.pad(c, r, mode="edge"), k, "valid"), 0, a)
    return np.apply_along_axis(lambda c: np.convolve(np.pad(c, r, mode="edge"), k, "valid"), 1, a)


def _minfilt3(a):
    p = np.pad(a, 1, mode="edge"); out = a.copy()
    for dx in (0, 1, 2):
        for dy in (0, 1, 2): out = np.minimum(out, p[dx:dx + a.shape[0], dy:dy + a.shape[1]])
    return out


def evaluated_points(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        mw = np.array(e.matrix_world)
        co = np.array([v.co[:] for v in me.vertices]); e.to_mesh_clear()
        pts.append(co @ mw[:3, :3].T + mw[:3, 3])
    return np.vstack(pts)


def press_pillow(pillow, presser_pts, clearance=0.002, soft=0.035, bulge=0.12, wrinkle=0.0022, seed=1, floor=None):
    """Dent the pillow's top panel under the presser (world points), with a soft spread, a rim bulge and wrinkles."""
    me = pillow.data; mw = pillow.matrix_world; inv = mw.inverted()
    co = np.array([v.co[:] for v in me.vertices]); wco = co @ np.array(mw)[:3, :3].T + np.array(mw)[:3, 3]
    top = co[:, 2] > 1e-6
    # a 5 mm height field of the presser's lowest surface over the pillow
    lo = wco[:, :2].min(0) - 0.05; hi = wco[:, :2].max(0) + 0.05; res = 0.005
    nx, ny = (np.ceil((hi - lo) / res)).astype(int) + 1
    hmin = np.full((nx, ny), np.inf)
    sel = (presser_pts[:, 0] > lo[0]) & (presser_pts[:, 0] < hi[0]) & (presser_pts[:, 1] > lo[1]) & (presser_pts[:, 1] < hi[1])
    pp = presser_pts[sel]
    ix = ((pp[:, 0] - lo[0]) / res).astype(int); iy = ((pp[:, 1] - lo[1]) / res).astype(int)
    np.minimum.at(hmin, (ix, iy), pp[:, 2])
    # fill tiny gaps between sampled points (min over a 3x3 neighbourhood)
    hmin = _minfilt3(hmin)
    vi = ((wco[:, 0] - lo[0]) / res).astype(int).clip(0, nx - 1); vj = ((wco[:, 1] - lo[1]) / res).astype(int).clip(0, ny - 1)
    under = hmin[vi, vj] - clearance
    d = np.where(top, np.maximum(0.0, wco[:, 2] - under), 0.0)          # how far each top vertex must go down
    if floor is not None:   # filling compresses to about 2.5 cm: the top never goes through the bottom panel
        d = np.minimum(d, np.maximum(0.0, wco[:, 2] - floor))
    # spread the dent through the fabric: a field on the grid, blurred, never less than the contact itself
    field = np.zeros((nx, ny)); cnt = np.zeros((nx, ny))
    np.add.at(field, (vi[top], vj[top]), d[top]); np.add.at(cnt, (vi[top], vj[top]), 1)
    field = np.where(cnt > 0, field / np.maximum(cnt, 1), 0)
    s1 = _gauss(field, soft / res); s1 *= (field.max() / max(s1.max(), 1e-9)) * 0.85
    s2 = _gauss(field, soft * 2.6 / res); s2 *= (field.max() / max(s2.max(), 1e-9))
    spread = np.maximum(field, s1)
    disp = np.where(top, np.maximum(d, spread[vi, vj]), 0.0)
    rim = np.clip(s2[vi, vj] - spread[vi, vj] * 1.2, 0, None) * bulge                 # fabric pushed out around the dent
    # radial compression wrinkles in the ring around the contact
    if d.max() > 0:
        c = wco[d > 0.5 * d.max()][:, :2].mean(0)
        ang = np.arctan2(wco[:, 1] - c[1], wco[:, 0] - c[0]); r = np.hypot(*(wco[:, :2] - c).T)
        rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 3)
        ring = np.clip(spread[vi, vj] / max(d.max(), 1e-9), 0, 1); ring = ring * (1 - ring) * 4
        wr = (np.sin(ang * 9 + ph[0] + r * 30) * 0.6 + np.sin(ang * 14 + ph[1]) * 0.4) * wrinkle * ring
    else: wr = 0
    new = wco.copy(); new[:, 2] = np.where(top, wco[:, 2] - disp + rim + wr, wco[:, 2])
    if floor is not None: new[:, 2] = np.where(top, np.maximum(new[:, 2], floor), new[:, 2])
    loc = (new - np.array(mw)[:3, 3]) @ np.linalg.inv(np.array(mw)[:3, :3]).T
    for v, p in zip(me.vertices, loc): v.co = p
    me.update()
    print(f"PILLOW {pillow.name}: max dent {d.max()*100:.1f} cm, spread {spread.max()*100:.1f} cm")


def cotton(name, color, pbr_fn, scale=3.2):
    """Pillowcase/sheet cotton: woven texture at real scale, soft sheen, no plastic highlight."""
    m = pbr_fn(name, "rough_linen", scale=scale, tint=color, sat=0.12, bump=0.6)
    P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Sheen Weight"].default_value = 0.6; P.inputs["Sheen Roughness"].default_value = 0.4
    P.inputs["Specular IOR Level"].default_value = 0.18
    return m
