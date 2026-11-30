"""Local geometry for the Cyrillic reference sign only; no building reexport."""
from pathlib import Path
import bpy
from mathutils import Vector
import hashlib
import json
import math
import os
ROOT=Path(__file__).resolve().parents[3]
BASE=(ROOT/'output/soviet-grocery-store/v6-reference-sign').resolve()
OUT=Path(os.environ.get('GROCERY_SIGN_RAW_DIR',str(BASE/'raw-b'))).resolve()
OUT.relative_to(BASE)
if OUT.exists():raise FileExistsError('Fresh sign authoring directory required')
SOURCE=ROOT/'output/soviet-grocery-store/v5-no-blue/candidate/soviet_grocery_store_v5.glb'
if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!='27a815fd0dc52d61be28c053dc49b4b0a4ed93da0bc7396ff984adeff11b1544':raise RuntimeError('v5 drift')
FONT=Path('C:/Windows/Fonts/arialnb.ttf')
if not FONT.is_file():raise FileNotFoundError(FONT)
OUT.mkdir(parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
text=bpy.data.curves.new('Reference Cyrillic sign ПРОДУКТЫ','FONT')
text.body='ПРОДУКТЫ';text.font=bpy.data.fonts.load(str(FONT))
text.align_x='CENTER';text.align_y='CENTER';text.size=1
text.space_character=1.03;text.extrude=.04;text.bevel_depth=.004;text.bevel_resolution=2;text.resolution_u=8
obj=bpy.data.objects.new('Raised reference sign ПРОДУКТЫ',text);bpy.context.collection.objects.link(obj)
obj.rotation_euler=(math.pi/2,0,0)
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
bpy.ops.object.convert(target='MESH')
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
verts=[v.co.copy() for v in obj.data.vertices]
lo=Vector((min(v[i] for v in verts) for i in range(3)));hi=Vector((max(v[i] for v in verts) for i in range(3)))
# Artistic fitted bounds entirely within the existing fascia. Only sign geometry
# changes; original ivory material is reattached during the exact GLB merge.
target_lo=Vector((1.045,-3.64,3.69));target_hi=Vector((4.495,-3.55,4.27))
for v in obj.data.vertices:
    for i in range(3):v.co[i]=target_lo[i]+(v.co[i]-lo[i])/(hi[i]-lo[i])*(target_hi[i]-target_lo[i])
mat=bpy.data.materials.new('Temporary sign export material');mat.diffuse_color=(.66,.61,.49,1);obj.data.materials.append(mat)
# Flat normals at the caps with real bevel geometry; no invented texture maps.
for p in obj.data.polygons:p.use_smooth=False
obj['sign_text']='ПРОДУКТЫ'
obj['text_override']='Explicit user request to match original reference overrides previous English generic signage for this sign only.'
obj.data.update()
tri=obj.modifiers.new('Explicit sign triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'reference_sign_source.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'reference_sign.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_tangents=False,export_extras=True)
metadata={'text':'ПРОДУКТЫ','font':str(FONT),'font_sha256':hashlib.sha256(FONT.read_bytes()).hexdigest(),'target_bounds_Zup':[list(target_lo),list(target_hi)],'method':'Local script-authored extruded font geometry, fitted from reference; approximate typeface, no exact font identity claimed.','sha256':hashlib.sha256((OUT/'reference_sign.glb').read_bytes()).hexdigest()}
(OUT/'sign-source.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(metadata,ensure_ascii=False))
