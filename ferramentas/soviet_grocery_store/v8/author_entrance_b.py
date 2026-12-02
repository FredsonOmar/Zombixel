"""Correct the inspected raw-a crossing artifacts and overly dark encoded glass."""
from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parents[3]
SOURCE=Path(__file__).with_name('author_entrance.py')
text=SOURCE.read_text(encoding='utf-8')
if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!='bac620d0916f4c64631e374f326c1ddb4d2f5a95e410ab2a0a02ab052304e214':raise RuntimeError('Frozen raw-a recipe drift')
changes={
 "OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-a'":"OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-b'",
 "img.pixels.foreach_set(pixels);img.pack()":"# Generated image packing preserves code values: encode the intended linear field.\nfor i in range(0,len(pixels),4):\n for channel in range(3):\n    linear=pixels[i+channel]*1.30\n    pixels[i+channel]=12.92*linear if linear<=.0031308 else 1.055*(linear**(1/2.4))-.055\nimg.pixels.foreach_set(pixels);img.pack()",
 "def record(o,material):":"# Reuse the original authored v7 metal atlas only on this replacement entrance.\nfor material,metalness in ((metal,.12),(panel,.08)):\n p=material.node_tree.nodes.get('Principled BSDF');p.inputs['Metallic'].default_value=metalness\n for name,socket in [('entrance-paint-base.png','Base Color'),('entrance-paint-roughness.png','Roughness')]:\n  image=bpy.data.images.load(str(ROOT/'output/soviet-grocery-store/v7-door-metal/candidate/maps'/name),check_existing=True)\n  image.pack();texture=material.node_tree.nodes.new('ShaderNodeTexImage');texture.image=image\n  if socket=='Roughness':\n   image.colorspace_settings.name='Non-Color';sep=material.node_tree.nodes.new('ShaderNodeSeparateColor');material.node_tree.links.new(texture.outputs['Color'],sep.inputs['Color']);material.node_tree.links.new(sep.outputs['Green'],p.inputs[socket])\n  else:material.node_tree.links.new(texture.outputs['Color'],p.inputs[socket])\ndef record(o,material):",
 "    o.data.materials.append(material)":"    o.data.materials.append(material)\n    if material in (metal,panel):\n        for old in list(o.data.uv_layers):o.data.uv_layers.remove(old)\n        uv=o.data.uv_layers.new(name='Entrance world paint UV')\n        for poly in o.data.polygons:\n            for li in poly.loop_indices:\n                v=o.data.vertices[o.data.loops[li].vertex_index].co\n                if abs(poly.normal.z)>.6:coord=((v.x+3.9)/2.35,(v.y+3.49)/.42)\n                elif abs(poly.normal.x)>.6:coord=((v.y+3.49)/.42,1-(v.z-.67)/2.94)\n                else:coord=((v.x+3.9)/2.35,1-(v.z-.67)/2.94)\n                uv.data[li].uv=coord",
 "(-3.85,-3.375,z-.020),(-1.60,-3.29,z+.020)":"(-3.85,-3.373,z-.020),(-1.60,-3.29,z+.020)",
 "[(-3.63,2.76,.22,.25,white),(-3.63,2.48,.23,.19,white),(-3.63,2.25,.23,.17,yellow),(-2.72,2.56,.30,.18,white),(-2.72,2.26,.31,.20,yellow),(-1.82,2.77,.18,.20,white),(-1.82,2.49,.18,.18,white),(-1.82,2.26,.18,.18,white)]":"[(-3.63,2.76,.22,.25,white),(-3.63,2.48,.23,.19,white),(-3.63,2.25,.23,.17,white),(-3.63,2.03,.23,.17,yellow),(-2.72,2.40,.30,.18,white),(-2.72,2.04,.31,.20,yellow),(-1.82,2.77,.18,.20,white),(-1.82,2.49,.18,.18,white),(-1.82,2.26,.18,.18,white)]",
}
for a,b in changes.items():
 if text.count(a)!=1:raise RuntimeError('Recipe anchor changed: '+a)
 text=text.replace(a,b)
exec(compile(text,str(SOURCE),'exec'),globals())
