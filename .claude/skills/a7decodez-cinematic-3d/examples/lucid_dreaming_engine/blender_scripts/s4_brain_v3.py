"""v3 opening · 5.92 s "दिमाग" → 8.30 s · the brain, seen whole after the camera comes out of her head.
Illustrative only: a glowing network inside a translucent brain (hemispheres, cerebellum, brain stem). No region is named
or implied and nothing here is a scan. Lateral three-quarter from the front left, a little above, so the shape reads at once.
"""
import bpy, os, math, random, sys
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_scene import *
from lib_brain import build_brain, _points

opt = args(); sc = reset(); random.seed(7)
C = Vector((0, 0, 1.4)); SIZE = 1.6
build_brain(C, Matrix.Identity(3), SIZE, pfc_on=float(os.environ.get("BR_PFC", "0")))
world_color(sc, (0.003, 0.004, 0.012), 1.0)
box("haze", (8, 8, 5), (0, 0, 1.5), volume_mat("hazev", density=0.03, color=(0.7, 0.75, 1.0), anisotropy=0.4))
rim = area("rim", (0.9, -1.8, 2.4), tuple(C), 30, size=1.5, color=(0.45, 0.4, 1.0)); rim.visible_camera = False
_points("motes", [Vector((random.uniform(-2.5, 2.5), random.uniform(-2.5, 2.5), random.uniform(0.0, 3.0))) for _ in range(220)],
        emission("mote_m3", (0.5, 0.55, 1.0), 3), 0.003)
off = Vector(tuple(float(v) for v in os.environ.get("BCAM", "-2.45,1.05,0.95").split(",")))
cam = camera(sc, tuple(C + off), tuple(C + Vector((0.0, 0.0, -0.08))), lens=float(os.environ.get("BLENS", "32")), fstop=4.0, focus=tuple(C))
bpy.context.view_layer.update()   # so the saved camera (motion graphics, depth) has its real matrix
print("CENTER", tuple(C), "CAM", tuple(round(c, 3) for c in cam.location))
render_setup(sc, opt, exposure=-0.3)
sc.cycles.transparent_max_bounces = 32
grade(sc, lift=(0.985, 0.98, 1.04), gain=(1.0, 1.0, 1.0), vignette=0.25, glare=0.5)
render(sc, opt["out"] or ROOT / "film" / "plates" / "brain_v3_test.png")
