"""Eight solid parts; local staging only. Blender Z-up metres."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/public-outdoor-shower'; OWNER='water-tower-footbridge-continuous-structures'
def claim():
 a,p=[json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
 if a.get('asset_id')!='public_outdoor_shower' or p.get('asset_id')!=a.get('asset_id') or a.get('owner')!=OWNER or p.get('owner')!=OWNER or not a.get('token') or p.get('claim_token')!=a.get('token') or a.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership guard failed')
 return a['token']
def main():
 import bpy,bmesh,math
 token=claim()
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 target=Path(args[0]).resolve() if args else OUT.resolve()
 if target==OUT.resolve() or not target.is_relative_to(OUT.resolve()) or not target.is_dir(): raise ValueError('target must be existing staging child')
 if (target/'raw.glb').exists(): raise FileExistsError('raw already exists')
 inventory={'units':'metres','coordinate_system':'glTF Y up','artistic_not_safety_spec':True,'parts':['Slab','Column','Arm_L','Arm_R','Head_L','Head_R','Knob_L','Knob_R'],'supports':[['Slab','Column'],['Column','Arm_L'],['Column','Arm_R'],['Arm_L','Head_L'],['Arm_R','Head_R'],['Column','Knob_L'],['Column','Knob_R']]}
 (target/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 def mat(name,color,metal,rough):
  m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 mineral=mat('Mineral slab',(.32,.33,.30),0,.9); steel=mat('Muted steel',(.22,.26,.27),.7,.42);dark=mat('Head underside',(.055,.065,.063),.3,.7)
 def triang(obj):
  bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free();obj.data.update()
 def box(name,lo,hi,material):
  # convert glTF x,y,z -> Blender x,-z,y
  center=[(lo[i]+hi[i])/2 for i in range(3)]; size=[hi[i]-lo[i] for i in range(3)]
  bpy.ops.mesh.primitive_cube_add(size=1,location=(center[0],-center[2],center[1]));o=bpy.context.object;o.name=name;o.dimensions=(size[0],size[2],size[1]);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);triang(o)
 def cylinder(name,x,y,z,r,depth,knob=False):
  bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=depth,location=(x,-z,y),rotation=((math.pi/2,0,0) if knob else (0,0,0)),end_fill_type='NGON',calc_uvs=True);o=bpy.context.object;o.name=name;o.data.materials.append(steel)
  if not knob:
   o.data.materials.append(dark)
   for face in o.data.polygons:
    if face.normal.z < -.9: face.material_index=1
  triang(o)
 box('Slab',[-.7,0,-.45],[.7,.1,.45],mineral);box('Column',[-.07,.1,-.07],[.07,2.24,.07],steel)
 for suffix,s in [('L',-1),('R',1)]:
  x=sorted([s*.07,s*.55]);box('Arm_'+suffix,[x[0],2.16,-.045],[x[1],2.24,.045],steel)
  cylinder('Head_'+suffix,s*.48,2.13,0,.105,.06)
  cylinder('Knob_'+suffix,s*.035,1.15,.095,.025,.05,True)
 if claim()!=token:raise RuntimeError('ownership changed')
 bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(target/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
if __name__=='__main__':main()
