"""Explicit thin-pane shadow approximation, renderer-only; frozen model untouched."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE/'study.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("BASE/'study-a'","BASE/'study-c'"),("scene.render.resolution_x=900;scene.render.resolution_y=650;scene.cycles.samples=128","scene.render.resolution_x=650;scene.render.resolution_y=470;scene.cycles.samples=64")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
a=text.index("capture('original-128',position,target,40,auto=False)");b=text.index('if material_before!=',a)
replacement="""capture('original-64',position,target,40,auto=False)
for o in panes:
 if not hasattr(o,'visible_shadow'):raise RuntimeError('Installed renderer lacks per-object shadow visibility')
 o.visible_shadow=False
capture('thin-pane-no-shadow-approximation',position,target,40,auto=False)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.35
capture('thin-pane-no-shadow-world035',position,target,40,auto=False)
"""
# Replaces code inside the fixed study's embedded renderer body only.
text=text[:a]+replacement+text[b:];text=text.replace("'samples_per_view':128","'samples_per_view':64")
text=text.replace("'camera_light_baseline':'Original world and three area lights as v18, original-128 vs shadow-caustics-128 changes only renderer object/light shadow-caustic flags. Extra external light appears only in last pair.'","'camera_light_baseline':'original-64 is unchanged v18 lighting; second disables shadow visibility only for seven optical objects while keeping camera/material/reflection/transmission identical; third additionally increases exterior world strength from .18 to .35. No extra lights.'")
text=text.replace("'limits':'Presentation study not a glass-material/model correction or native Godot test. Last control omits original seven glass meshes only for diagnosis.'","'limits':'Thin-pane no-shadow approximation ignores Fresnel/absorption along shadow rays; not exact physical caustics. Camera-ray material/refraction still original. No GLB, no geometry/material mutation, no internal lights. Renderer-only comparison, not engine integration or appearance approval.'")
# Fixed project-owned source and literal body, no untrusted executable text.
exec(compile(text,str(SOURCE),'exec'),globals())
