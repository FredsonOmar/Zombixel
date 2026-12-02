"""Real GLB reimport; physical thin transmission and no invented room content."""
from pathlib import Path
import os,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
probe="""glass_probe=[]
for obj in meshes:
 for slot in obj.material_slots:
  material=slot.material
  if material and material.name=='V9 Entrance clear optical glass':
   bs=material.node_tree.nodes.get('Principled BSDF')
   if bs is None:raise RuntimeError('Glass not imported to Principled shader')
   transmission=bs.inputs.get('Transmission Weight')
   if transmission is None or transmission.default_value<.999:raise RuntimeError('Imported shader is not transmissive')
   glass_probe.append({'object':obj.name,'transmission':float(transmission.default_value),'ior':float(bs.inputs['IOR'].default_value),'roughness':float(bs.inputs['Roughness'].default_value),'metallic':float(bs.inputs['Metallic'].default_value)})
if len(glass_probe)!=6:raise RuntimeError('Imported glass pane count')
"""
changes={
 "BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v9-glass'",
 "MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'model-r3/soviet_grocery_store_v3.glb'))).resolve()":"MODEL=Path(os.environ.get('GROCERY_V9_MODEL',str(BASE/'candidate/soviet_grocery_store_v9.glb'))).resolve()",
 "DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders-final'))).resolve()":"DEST=Path(os.environ.get('GROCERY_V9_RENDER',str(BASE/'renders'))).resolve()",
 "if not meshes:raise RuntimeError('Empty GLB')":"if not meshes:raise RuntimeError('Empty GLB')\n"+probe,
 "    capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)":"    if os.environ.get('GROCERY_V9_OVERVIEW')=='1':capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)",
 "report={'model':":"scene.render.resolution_x=1400;scene.render.resolution_y=1200\ncapture('entrance-glass-close',(-4.5,-12,2.5),(-2.73,-3.4,2.1),70,auto=False)\nreport={'model':",
 "'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()":"'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'base_renderer_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'glass_import_probe':glass_probe",
}
for a,b in changes.items():
 if text.count(a)!=1:raise RuntimeError('Capture anchor drift: '+a)
 text=text.replace(a,b)
exec(compile(text,str(SOURCE),'exec'),globals())
