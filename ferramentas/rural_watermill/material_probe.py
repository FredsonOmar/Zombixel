"""Matched wheel diagnostics, without modifying model bytes."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
script=ROOT/'ferramentas/rural_watermill/render.py';code=script.read_text(encoding='utf8')
cut=code.index("render('whole',")
exec(compile(code[:cut],str(script),'exec'),globals())
base=ROOT/'output/rural-watermill/material-probe';base.mkdir(exist_ok=True)
for mode in ('no-normal','neutral'):
 OUT=base/mode;OUT.mkdir(exist_ok=True)
 for m in bpy.data.materials:
  if not m.use_nodes:continue
  p=m.node_tree.nodes.get('Principled BSDF')
  if p:
   for l in list(p.inputs['Normal'].links):m.node_tree.links.remove(l)
   if mode=='neutral':
    for slot in ('Base Color','Roughness','Metallic'):
     for l in list(p.inputs[slot].links):m.node_tree.links.remove(l)
    p.inputs['Base Color'].default_value=(.32,.19,.09,1);p.inputs['Roughness'].default_value=.7
 render('detail')
