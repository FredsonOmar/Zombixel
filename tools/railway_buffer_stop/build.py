"""Original artistic railway buffer stop, metres, Z-up; local Mixar/bpy only."""
import bpy, bmesh, json, hashlib, sys, argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent

def guard():
 a=json.loads((HERE/'ownership.json').read_text(encoding='utf-8')); b=json.loads((HERE/'production.json').read_text(encoding='utf-8'))
 if a.get('asset_id')!='railway_buffer_stop' or b.get('asset_id')!=a['asset_id'] or a.get('owner')!='fuel-market-urban-industrial-follow-on' or b.get('owner')!=a['owner'] or a.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending') or not a.get('token'): raise RuntimeError('claim guard failed')
 return a['token']

def main():
 token=guard(); ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:]); out=Path(opt.output).resolve()
 if not out.is_relative_to((ROOT/'output/railway-buffer-stop').resolve()): raise ValueError('output outside authorized area')
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 def mat(name,color,metal,rough):
  m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
 steel=mat('Steel painted muted iron',(.15,.19,.18),.72,.56); trim=mat('Steel plate',(.23,.25,.23),.78,.58); rubber=mat('Dark rubber',(.027,.031,.029),0,.85); concrete=mat('Worn concrete',(.45,.44,.41),0,.9)
 record=next(r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets'] if r['asset_id']=='concrete_floor_worn_001'); sources=[]; p=concrete.node_tree.nodes.get('Principled BSDF')
 for suffix,role,slot,space in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
  path=ROOT/'assets/residential_quality/textures/concrete_floor_worn_001'/('concrete_floor_worn_001_'+suffix+'_1k.jpg'); digest=hashlib.sha256(path.read_bytes()).hexdigest()
  if digest!=record['maps'][role]['sha256']: raise ValueError('concrete source hash mismatch')
  sources.append({'path':path.relative_to(ROOT).as_posix(),'role':role,'sha256':digest,'license':'CC0-1.0; existing Poly Haven provenance'}); tex=concrete.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(path),check_existing=True); tex.image.colorspace_settings.name=space
  if slot: concrete.node_tree.links.new(tex.outputs['Color'],p.inputs[slot])
  else:
   normal=concrete.node_tree.nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.32; concrete.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color']); concrete.node_tree.links.new(normal.outputs['Normal'],p.inputs['Normal'])
 def cube(name,loc,size,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
 def prism(name,x,poly,m):
  verts=[(x+dx,y,z) for dx in (-.10,.10) for y,z in poly]; faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]; me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); me.materials.append(m); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); uv=bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
   axis=max(range(3),key=lambda k:abs(f.normal[k])); axes=[i for i in range(3) if i!=axis]
   for l in f.loops:l[uv].uv=(l.vert.co[axes[0]],l.vert.co[axes[1]])
  bm.to_mesh(me); bm.free(); me.update()
 for x,side in [(-.8,'left'),(.8,'right')]:
  for y,label in [(-.82,'front'),(.82,'rear')]:cube('footing_'+side+'_'+label,(x,y,.12),(.48,.54,.24),concrete)
  cube('base_'+side,(x,0,.32),(.25,2.15,.16),steel)
  # Opposite legs end in separate horizontal seats at a shared apex,
  # not two full overlapping caps with coincident exterior faces.
  prism('frame_front_'+side,x,[(-.95,.4),(-.69,.4),(-.06,1.48),(-.24,1.48)],steel)
  prism('frame_rear_'+side,x,[(.95,.4),(.69,.4),(-.06,1.48),(.12,1.48)],steel)
 for y,label in [(-.82,'front'),(.82,'rear')]:cube('cross_tie_'+label,(0,y,.32),(1.35,.12,.12),steel)
 cube('beam',(0,-.16,1.58),(2.25,.34,.2),steel)
 for x,side in [(-.65,'left'),(.65,'right')]:
  cube('plate_'+side,(x,-.35,1.58),(.54,.04,.44),trim)
  cube('pad_'+side,(x,-.425,1.58),(.40,.11,.31),rubber)
  for dx in (-.225,.225):
   for dz in (-.18,.18):cube('bolt_'+side+'_'+str(dx)+'_'+str(dz),(x+dx,-.375,1.58+dz),(.04,.01,.04),steel)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True)
 if guard()!=token: raise RuntimeError('claim changed')
 out.with_suffix('.build.json').write_text(json.dumps({'sources':sources},indent=2),encoding='utf-8')
if __name__=='__main__':main()
