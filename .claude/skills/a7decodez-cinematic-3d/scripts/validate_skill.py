#!/usr/bin/env python3
"""Validate the a7decodez-cinematic-3d skill: structure, frontmatter, links, scripts, repositories, catalogue.

  python3 validate_skill.py [--json report.json]
Exit 1 if a required item fails; optional repositories that are absent are reported as WARN.
"""
import json, os, py_compile, re, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REQUIRED = ["SKILL.md", "references/STYLE_BIBLE.md", "references/CINEMATOGRAPHY.md", "references/TRANSITIONS.md",
            "references/SOUND_DESIGN.md", "references/SCIENTIFIC_ACCURACY.md", "references/REPOSITORY_MAP.md",
            "references/PRODUCTION_PIPELINE.md", "references/QUALITY_CONTROL.md", "templates/PROJECT_BRIEF.md",
            "templates/SHOT_LIST.md", "templates/SFX_MANIFEST.md", "templates/ASSET_MANIFEST.md",
            "templates/RENDER_CHECKLIST.md", "examples/APPROVED_PRODUCTION_EXAMPLE.md",
            "scripts/sfx_catalog.py", "scripts/narration_analysis.py", "scripts/render_qc.py",
            "examples/lucid_dreaming_engine/film/build_film.py", "examples/lucid_dreaming_engine/blender_scripts/lib_scene.py"]
REPOS = {  # path: required?
    "/home/user/OpenMontage/AGENT_GUIDE.md": True,
    "/home/user/OpenMontage/pipeline_defs/cinematic.yaml": True,
    "/home/user/a7decodez/sfx-kit/sounds.json": True,
    "/home/user/agent-video-toolkit/tools/qc.py": False,
    "/home/user/blender-agent-studio/plugins/blender-agent-studio/skills": False,
    "/home/user/3d-gen/README.md": False,
    "/home/user/ext/video-to-blender/skills/procedural-blender-nodes/SKILL.md": False,
    "/home/user/ext/mcp-for-blender/README.md": False,
    "/home/user/ext/BlenderProc/README.md": False,
    "/home/user/ext/sverchok/README.md": False,
    "/home/user/ext/Natron/README.md": False,
    "/home/user/ext/video-production-skills/skills/video-evaluate/SKILL.md": False,
    "/home/user/ext/agent-video-editor/skills/editing-videos/library/catalog.json": False,
}
# Added by the 2026-12-16 repair; reported after the original 64 checks so those stay comparable run to run.
REQUIRED_V2 = ["README.md", "TEST_REPORT.md", "references/BLENDER_COMPATIBILITY.md", "scripts/keyword_timing.py",
               "scripts/pipeline_check.py", "scripts/render_estimate.py", "scripts/cycles_cpu.py", "scripts/sfx_synth.py",
               "scripts/sfx_fetch_commons.py"]
OPTIONAL_V2 = {"/home/user/a7-sfx-library/sounds.json": "A7 library (regenerate: scripts/sfx_synth.py)"}
res = []


def rec(name, ok, detail="", required=True):
    res.append(dict(check=name, result="PASS" if ok else ("FAIL" if required else "WARN"), detail=detail))


for f in REQUIRED: rec(f"file {f}", (SKILL / f).exists())

md = (SKILL / "SKILL.md").read_text()
m = re.match(r"^---\n(.*?)\n---\n", md, re.S)
fm = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M)) if m else {}
rec("frontmatter name = folder", fm.get("name") == SKILL.name, fm.get("name", "missing"))
rec("description <= 1024 chars", 0 < len(fm.get("description", "")) <= 1024, f"{len(fm.get('description', ''))} chars")
rec("SKILL.md concise (< 160 lines)", md.count("\n") < 160, f"{md.count(chr(10))} lines")

# every backticked relative path in the markdown files must exist
missing = []
for p in list(SKILL.glob("*.md")) + list(SKILL.glob("references/*.md")) + list(SKILL.glob("templates/*.md")) + list(SKILL.glob("examples/*.md")):
    for ref in re.findall(r"`((?:references|templates|examples|scripts)/[\w./-]+)`", p.read_text()):
        if not (SKILL / ref).exists(): missing.append(f"{p.name}: {ref}")
rec("internal paths resolve", not missing, "; ".join(missing[:8]) or "all resolve")

for s in sorted(SKILL.glob("scripts/*.py")) + sorted(SKILL.glob("examples/lucid_dreaming_engine/**/*.py")):
    try: compile(s.read_text(encoding="utf-8"), str(s), "exec"); ok, d = True, ""
    except SyntaxError as e: ok, d = False, str(e)[:200]
    rec(f"compiles {s.relative_to(SKILL)}", ok, d)

for path, req in REPOS.items(): rec(f"repo path {path}", Path(path).exists(), "", required=req)

cat = SKILL / "references/sfx_catalogue.json"
if cat.exists():
    d = json.load(open(cat)); usable = sum(1 for e in d["sounds"] if e["exists"])
    rec("sfx catalogue built", d["count"] > 0, f"{d['count']} entries, {usable} files on disk")
else:
    rec("sfx catalogue built", False, "run scripts/sfx_catalog.py build")

n_original = len(res)
for f in REQUIRED_V2: rec(f"file {f}", (SKILL / f).exists())
for path, what in OPTIONAL_V2.items(): rec(f"library {what}", Path(path).exists(), path, required=False)
try:
    import importlib.util; ok = importlib.util.find_spec("websockets") is not None
except Exception: ok = False
rec("python package websockets (OpenMontage full registry)", ok, "pip install 'websockets>=14.0'", required=False)
if cat.exists():
    cats = {c for e in d["sounds"] for c in e.get("a7_categories", [])}
    need = {"environment_ambience", "room_tone", "weather", "nature", "city_urban", "underwater", "cinematic_atmosphere", "lab_science"}
    rec("catalogue covers the ambience categories", need <= cats, f"missing {sorted(need - cats)}" if not need <= cats else f"{len(need)} categories present")

for r in res: print(f"{r['result']:4s} {r['check']}  {r['detail']}")
fails = [r for r in res if r["result"] == "FAIL"]
print(f"\noriginal structure checks: {sum(r['result'] == 'PASS' for r in res[:n_original])}/{n_original} pass; "
      f"repair checks: {sum(r['result'] == 'PASS' for r in res[n_original:])}/{len(res) - n_original} pass")
print(f"{len(res)} checks: {sum(r['result'] == 'PASS' for r in res)} pass, {sum(r['result'] == 'WARN' for r in res)} warn, {len(fails)} fail")
if "--json" in sys.argv: json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
sys.exit(1 if fails else 0)
