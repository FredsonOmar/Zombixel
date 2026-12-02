"""Original local integrated picnic table. Dimensions metres, authored Z up."""
import bpy,bmesh,hashlib,json,sys,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
def guard():
 a=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'));b=json.loads((HERE/'production.json').read_text(encoding='utf-8'))
 if a.get('asset_id')!='urban_picnic_table' or b.get('asset_id')!=a['asset_id'] or a.get('owner')!='fuel-market-urban-industrial-follow-on' or b.get('owner')!=a['owner'] or a.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending') or not a.get('token'):raise ValueError('claim guard failed')
 return a['token']
def main():
 token=guard();p=argparse.ArgumentParser();p.add_argument('--output',required=True);out=Path(p.parse_args(sys.argv[sys.argv.index('--')+1:]).output).resolve()
 if not out.is_relative_to((ROOT/'output/urban-picnic-table').resolve()):raise ValueError('outside staging')
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def material(name,color,metal,rough):
  m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 steel=material('Powder coated graphite steel',(.105,.13,.12),.72,.58);wood=material('Weathered solid timber',(.45,.28,.14),0,.8)
 rec=next(r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets'] if r['asset_id']=='wood_planks');sources=[];bs=wood.node_tree.nodes.get('Principled BSDF')
 for role,slot,space in [('diffuse','Base Color','sRGB'),('roughness','Roughness','Non-Color'),('normal_opengl',None,'Non-Color')]:
  row=rec['maps'][role];path=ROOT/row['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
  if h!=row['sha256']:raise ValueError('source hash mismatch')
  sources.append({'path':row['path'],'sha256':h,'role':role,'license':'CC0-1.0 Poly Haven'});t=wood.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True);t.image.colorspace_settings.name=space
  if slot:wood.node_tree.links.new(t.outputs['Color'],bs.inputs[slot])
  else:
   n=wood.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.35;wood.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);wood.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
 def cube(name,loc,size,mat,wooduv=False):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
  if wooduv:
   uv=o.data.uv_layers.active.data
   for poly in o.data.polygons:
    for li in poly.loop_indices:
     v=o.data.vertices[o.data.loops[li].vertex_index].co
     # One interior plank, common UV to albedo, roughness and normal.
     if abs(poly.normal.x)>.5:
      u=.03+.94*(v.y/size[1]+.5);transverse=v.z/size[2]+.5
     else:
      u=.03+.94*(v.x/size[0]+.5);transverse=v.y/size[1]+.5 if abs(poly.normal.z)>.5 else v.z/size[2]+.5
     uv[li].uv=(u,.76+.085*transverse)
  return o
 def prism(name,x,poly):
  verts=[(x+dx,y,z) for dx in (-.045,.045) for y,z in poly];faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(steel);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);uv=bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
   axis=max(range(3),key=lambda k:abs(f.normal[k]));axes=[i for i in range(3) if i!=axis]
   for l in f.loops:l[uv].uv=(l.vert.co[axes[0]],l.vert.co[axes[1]])
  bm.to_mesh(me);bm.free();me.update()
 for i in range(5):cube('table_board_%02d'%i,(0,(i-2)*.166,.755),(1.8,.15,.05),wood,True)
 for side,y in [('front',-.69),('rear',.69)]:
  for i in range(2):cube('seat_'+side+'_%02d'%i,(0,y+(i-.5)*.146,.465),(1.8,.13,.05),wood,True)
 for end,x in [('left',-.68),('right',.68)]:
  for s,label in [(-1,'front'),(1,'rear')]:
   cube('foot_'+end+'_'+label,(x,s*.69,.012),(.19,.22,.024),steel)
   # Sloped leg rises from outer foot to under tabletop.
   prism('diagonal_'+end+'_'+label,x,[(s*.76,.024),(s*.62,.024),(s*.25,.68),(s*.36,.68)] if s<0 else [(s*.62,.024),(s*.76,.024),(s*.36,.68),(s*.25,.68)])
  # Side-mounted on the inward face of both legs, not intersecting them.
  cube('seat_crossbeam_'+end,(x+(.09 if x<0 else -.09),0,.41),(.09,1.55,.06),steel)
  cube('top_crossbeam_'+end,(x,0,.705),(.09,.81,.05),steel)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 out.parent.mkdir(parents=True,exist_ok=True);bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True)
 if guard()!=token:raise RuntimeError('ownership changed')
 out.with_suffix('.build.json').write_text(json.dumps({'sources':sources},indent=2),encoding='utf-8')
if __name__=='__main__':main()
