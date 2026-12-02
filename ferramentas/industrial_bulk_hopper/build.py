"""Original local industrial hopper, artistic dimensions in metres, Z up."""
import bpy, bmesh, json, hashlib, sys, argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent

def guard():
 a=json.loads((HERE/'ownership.json').read_text()); b=json.loads((HERE/'production.json').read_text())
 if a.get('owner')!='fuel-market-urban-industrial-follow-on' or b.get('owner')!=a['owner'] or a.get('asset_id')!='industrial_bulk_hopper' or b.get('asset_id')!=a['asset_id'] or a.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending') or not a.get('token'): raise RuntimeError('ownership guard failed')
 return a['token']

def main():
 token=guard(); parser=argparse.ArgumentParser(); parser.add_argument('--output',required=True); args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]); out=Path(args.output).resolve(); allowed=(ROOT/'output/industrial-bulk-hopper').resolve()
 if not out.is_relative_to(allowed): raise ValueError('output outside authorized directory')
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 def mat(name,col,metal,rough):
  m=bpy.data.materials.new(name); m.diffuse_color=(*col,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*col,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
 steel=mat('Coated grey green steel',(.16,.23,.205),.7,.63); edge=mat('Structural steel',(.22,.26,.25),.75,.58); concrete=mat('Weathered concrete',(.45,.44,.40),0,.9)
 sources=[]; record=next(r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets'] if r['asset_id']=='concrete_floor_worn_001'); p=concrete.node_tree.nodes.get('Principled BSDF')
 for suffix,role,slot,space in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
  path=ROOT/'assets/residential_quality/textures/concrete_floor_worn_001'/('concrete_floor_worn_001_'+suffix+'_1k.jpg'); digest=hashlib.sha256(path.read_bytes()).hexdigest()
  if digest!=record['maps'][role]['sha256']: raise ValueError('source mismatch')
  sources.append({'path':path.relative_to(ROOT).as_posix(),'sha256':digest,'role':role,'license':'CC0-1.0; existing Poly Haven provenance'})
  tex=concrete.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(path),check_existing=True); tex.image.colorspace_settings.name=space
  if slot: concrete.node_tree.links.new(tex.outputs['Color'],p.inputs[slot])
  else:
   normal=concrete.node_tree.nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.32; concrete.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color']); concrete.node_tree.links.new(normal.outputs['Normal'],p.inputs['Normal'])
 def mesh(name, verts, faces, material):
  me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); me.materials.append(material)
  bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); uv=bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
   n=f.normal; axis=max(range(3),key=lambda k:abs(n[k])); axes=[i for i in range(3) if i!=axis]
   for l in f.loops: l[uv].uv=(l.vert.co[axes[0]],l.vert.co[axes[1]])
  bm.to_mesh(me); bm.free(); me.update(); return ob
 def cube(name, loc, size, m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
 # Four separately closed tapered quadrilateral solids, joined on corner planes.
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 # vertices per wall: outer bottom, outer top and corresponding inner ring, with matching diagonal corner seams
 def ring(x,y,z): return [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
 bo,bi=ring(.60,.50,2.35),ring(.48,.38,2.35); to,ti=ring(2,1.6,4.65),ring(1.88,1.48,4.65)
 for i,name in enumerate(('south','east','north','west')):
  j=(i+1)%4; verts=[bo[i],bo[j],to[j],to[i],bi[i],bi[j],ti[j],ti[i]]; mesh('wall_'+name,verts,faces,steel)
 # Hollow outlet, frame and lip use separate rectangular members.
 for name,x,y,sx,sy in [('south',0,-.44,.96,.12),('north',0,.44,.96,.12),('east',.54,0,.12,1.0),('west',-.54,0,.12,1.0)]: cube('throat_'+name,(x,y,2.10),(sx,sy,.5),steel)
 for name,x,y,sx,sy in [('south',0,-1.55,4,.18),('north',0,1.55,4,.18),('east',1.91,0,.18,2.92),('west',-1.91,0,.18,2.92)]: cube('top_rim_'+name,(x,y,4.74),(sx,sy,.18),edge)
 for x in (-1,1):
  for y in (-1,1):
   suffix=('e' if x>0 else 'w')+('n' if y>0 else 's'); cube('footing_'+suffix,(x*1.75,y*1.35,.20),(.65,.65,.4),concrete); cube('leg_'+suffix,(x*1.75,y*1.35,1.48),(.20,.20,2.16),edge)
 for y,n in [(-1,'s'),(1,'n')]: cube('frame_'+n,(0,y*1.35,2.65),(3.7,.2,.18),edge)
 for x,n in [(-1,'w'),(1,'e')]: cube('frame_'+n,(x*1.75,0,2.65),(.20,2.5,.18),edge)
 # Sloping-end outriggers touch hopper and side frame without filling the outlet.
 def extrude_xz(name,poly,y0,y1):
  v=[(x,y,z) for y in (y0,y1) for x,z in poly]; mesh(name,v,faces,edge)
 for sign in (-1,1):
  x0=.60+(2.0-.60)*(2.56-2.35)/2.30; x1=.60+(2.0-.60)*(2.74-2.35)/2.30
  extrude_xz('frame_outrigger_'+str(sign),[(sign*x0,2.56),(sign*1.65,2.56),(sign*1.65,2.74),(sign*x1,2.74)],-.08,.08)
 # Mitered diagonal plates meet the inner leg and frame underside face-to-face.
 for x in (-1,1):
  for y in (-1,1):
   extrude_xz('brace_'+str(x)+'_'+str(y),[(x*1.65,1.65),(x*1.65,1.80),(x*1.20,2.56),(x*1.10,2.56)],y*1.35-.05,y*1.35+.05)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True)
 if guard()!=token: raise RuntimeError('ownership changed')
 out.with_suffix('.build.json').write_text(json.dumps({'sources':sources},indent=2))
if __name__=='__main__': main()
