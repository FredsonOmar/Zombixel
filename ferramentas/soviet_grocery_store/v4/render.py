"""Exact prior camera/light recipe, with an additional wall close-up for A/B.
The only source adaptation is the owned output root. No material or geometry edit.
"""
from pathlib import Path
import hashlib
import os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
anchor="BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'"
if text.count(anchor)!=1:raise RuntimeError('Prior renderer root anchor changed')
text=text.replace(anchor,"BASE=ROOT/'output/soviet-grocery-store/v4-localized-finish'")
anchor="MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'model-r3/soviet_grocery_store_v3.glb'))).resolve()"
if text.count(anchor)!=1:raise RuntimeError('Prior renderer model anchor changed')
text=text.replace(anchor,"MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'candidate-d/soviet_grocery_store_v4.glb'))).resolve()")
# Batch controls retain every original numerical capture setting.
anchor="report={'model':"
if text.count(anchor)!=1:raise RuntimeError('Prior renderer report anchor changed')
close="""
if os.environ.get('GROCERY_SURFACE_DETAIL')=='1':
    scene.render.resolution_x=1500;scene.render.resolution_y=1050
    capture('wall-material-detail',(-9,-11,2.5),(-4.7,-3.4,2.3),62,auto=False)
"""
text=text.replace(anchor,close+anchor)
text=text.replace("'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()", "'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'prior_renderer_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()")
# Evaluates exclusively the already-inspected project-owned renderer, never chat
# or remote input. The revision overrides only literal paths and an extra camera.
exec(compile(text,str(SOURCE), 'exec'),globals())
