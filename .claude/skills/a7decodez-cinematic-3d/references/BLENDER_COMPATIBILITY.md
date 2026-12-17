# Blender compatibility (audited 2026-12-16)

The production Blender is **4.2.9 LTS**, CPU only. It rendered every approved Lucid Dreaming plate.
**Do not upgrade it automatically.** An upgrade changes Cycles sampling, the light tree, OIDN, hair and node defaults, so approved plates would not reproduce exactly. Upgrade only with the owner's approval, and only after a side-by-side render of an approved plate in both versions.

| Integration | Needs | Works on 4.2.9 here? | Evidence | Use |
|---|---|---|---|---|
| Lucid Dreaming engine (`examples/lucid_dreaming_engine`, `blender_scripts`) | 4.2 LTS | **yes, tested** | approved film; "crowd" plate re-rendered in this audit | reference implementation |
| `scripts/cycles_cpu.py` (quality-neutral CPU settings) | 4.2+ (`render_pre` handler) | **yes, tested** | A/B render in TEST_REPORT.md | optional speed flag |
| OpenMontage `blender_world` tool | its own runtime; hints "Blender 4.5 LTS" | **doctor passes** (see TEST_REPORT.md); full world builds are untested on 4.2 | registry lists it AVAILABLE | optional; prefer the house scene scripts |
| agent-video-toolkit `tools/blender_render.py` | 4.2+ (`MIN_VERSION = (4, 2)`, made on 5.3) | meets the minimum; not run here | source | optional |
| DLR-RM/BlenderProc | downloads Blender 4.2.1 itself, or `--custom-blender-path` | likely (same 4.2 series); **not installed** | `InstallUtility.py`: "right now only support blender-4.2.1" | optional, physics-settled set dressing |
| ahujasid/mcp-for-blender (add-on) | `bl_info` blender (3, 0, 0) | add-on minimum met; **not installed** (needs a desktop Blender and an MCP client) | `addon.py` | optional, interactive work on the owner's computer |
| nortikin/sverchok | `bl_info` (3, 5, 0); README targets 4.5 and 5.1 | minimum met; **untested** | `__init__.py` | optional, parametric science forms |
| gokayfem/video-to-blender (nodekit) | **5.2+** (sets modifier inputs the 5.2 way; CI uses 5.2.2) | **no** | README | method only, until a 5.2 install is approved |
| a7decodez/blender-agent-studio plugin | tested on 5.2 | untested on 4.2; **not installed** | README | read its skills for method |
| a7decodez/3d-gen (exports GLB/FBX/OBJ) | any Blender with the glTF importer | yes, for GLB import (4.2 ships the importer) | format | optional characters |
| Natron | a separate application, not Blender | not installed | none | not needed: the Blender compositor and the NumPy/OpenCV finishing pass cover it |

## If Blender 5.2+ is ever wanted (owner approval required)

1. Install it **side by side** (portable tarball in `~/blender-5.x/`). Keep `blender` on PATH pointing at 4.2.9.
2. Render one approved plate in both versions at the approved settings, and compare them in a contact sheet with a pixel-difference map.
3. Use 5.x only for new work that needs it (nodekit), selected explicitly with `BLENDER=~/blender-5.x/blender`.
4. Never re-render an approved shot in a new version without approval.
