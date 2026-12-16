"""v6 design preview of the heroine: a neutral studio (soft key, fill, rim), three views: face close-up, three-quarter
bust, full body. Usage: blender -b --python s0_heroine_sheet.py -- --samples N --res W --out file.png  (VIEW=face|bust|full)"""
import os, sys, math, bpy
sys.path.insert(0, os.path.dirname(__file__))
from lib_scene import *
opt = args(); reset(); sc = bpy.context.scene
VIEW = os.environ.get("VIEW", "face")
arm, body = load_character()
if os.environ.get("SLEEPWEAR", "1") == "1": sleepwear(body)   # the tee she wears in the film
bpy.context.view_layer.update()
for side, s_ in (("Left", 1), ("Right", -1)):     # arms relaxed down from the T-pose
    pose_world(arm, f"{side}Arm", (0.18 * s_, 0.02, -1)); pose_world(arm, f"{side}ForeArm", (0.10 * s_, -0.10, -1)); pose_world(arm, f"{side}Hand", (0.06 * s_, -0.08, -1))
    curl_fingers(arm, side, 0.25, 0.2)
bpy.context.view_layer.update()
head = bone_head(arm, "Head"); eye = (bone_head(arm, "LeftEye") + bone_head(arm, "RightEye")) / 2
world_color(sc, (0.035, 0.040, 0.060), 0.6)
floor = plane("floor", (8, 8), (0, 0, 0), mat("floor_m", (0.05, 0.055, 0.07), rough=0.6))
bg = plane("bg", (8, 5), (0, 2.2, 2.5), mat("bg_m", (0.06, 0.065, 0.085), rough=0.9), rot=(math.radians(90), 0, 0))
area("key", (-1.4, -2.0, 2.3), tuple(head), 90, size=1.6, color=(1.0, 0.96, 0.92))
area("fill", (1.8, -1.6, 1.4), tuple(head), 18, size=2.0, color=(0.75, 0.82, 1.0))
area("rim", (0.9, 1.6, 2.4), tuple(head), 120, size=0.8, color=(0.75, 0.85, 1.0))
if VIEW == "face":
    camera(sc, tuple(eye + Vector((0.0, -1.25, 0.02))), tuple(eye + Vector((0, 0, -0.05))), lens=85, fstop=2.8, focus=eye)
elif VIEW == "bust":
    camera(sc, tuple(eye + Vector((-0.9, -1.6, -0.05))), tuple(eye + Vector((0, 0, -0.22))), lens=70, fstop=2.8, focus=eye)
elif VIEW == "full34":   # full body, three-quarter
    camera(sc, (-2.45, -3.45, 0.95), (0, 0, 0.82), lens=50, fstop=5.6, focus=Vector((0, 0, 0.9)))
else:
    camera(sc, (0.0, -4.2, 0.95), (0, 0, 0.82), lens=50, fstop=5.6, focus=Vector((0, 0, 0.9)))
render_setup(sc, opt, exposure=0.0)
render(sc, opt["out"])
