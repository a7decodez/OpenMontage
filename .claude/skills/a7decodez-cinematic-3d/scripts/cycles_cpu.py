"""Quality-neutral Cycles CPU settings, applied just before each render without editing the scene scripts.

Load it in front of any scene script:

  blender -b --python scripts/cycles_cpu.py --python blender/scripts/<scene>.py -- <scene args>

It registers a render_pre handler that, right before Cycles starts, sets only options that do not change the image:
  - threads AUTO (every core)
  - render.use_persistent_data = True (keeps the BVH and images between frames of an animation; no effect on a still)
  - cycles.use_auto_tile = False when the frame fits in memory (one tile: no per-tile restart cost; same image)
  - Embree BVH on the CPU, as Blender's default

It does NOT touch samples, adaptive threshold, denoiser or its prefilter, bounces, caustics, resolution, filter width,
colour management or anything else the approved look depends on. A change to any of those needs the owner's approval
and a side-by-side check (QUALITY_CONTROL.md).

Measured on the Lucid Dreaming "crowd" plate (Blender 4.2.9, 4 CPU cores): see TEST_REPORT.md for the A/B time and the
pixel difference. Set A7_CPU_NEUTRAL=0 to disable without removing the flag.
"""
import os
import bpy

MAX_SINGLE_TILE_PIXELS = 4096 * 4096


@bpy.app.handlers.persistent          # survives read_factory_settings() inside a scene script
def _apply(scene, *_):
    if os.environ.get("A7_CPU_NEUTRAL", "1") == "0" or scene.render.engine != "CYCLES":
        return
    r, c = scene.render, scene.cycles
    r.threads_mode = "AUTO"
    r.use_persistent_data = True
    w = r.resolution_x * r.resolution_percentage // 100; h = r.resolution_y * r.resolution_percentage // 100
    if w * h <= MAX_SINGLE_TILE_PIXELS:
        c.use_auto_tile = False
    print(f"[cycles_cpu] neutral CPU settings on {scene.name}: threads AUTO, persistent data, "
          f"auto tile {'off' if not c.use_auto_tile else 'on'} ({w}x{h}); samples {c.samples}, denoiser {c.denoiser} unchanged")


if _apply not in bpy.app.handlers.render_pre:
    bpy.app.handlers.render_pre.append(_apply)
