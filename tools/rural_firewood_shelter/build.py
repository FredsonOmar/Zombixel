"""Original compact empty firewood shelter, artistic metres, Z up."""
import bpy, bmesh, json, hashlib, sys, argparse, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent

def guard():
 a=json.loads((HERE/'ownership.json').read_text()); b=json.loads((HERE/'production.json').read_text())
 if a.get('owner')!='fuel-market-urban-industrial-follow-on' or b.get('owner')!=a['owner'] or a.get('asset_id')!='rural_firewood_shelter' or b.get('asset_id')!=a['asset_id'] or a.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending') or not a.get('token'): raise RuntimeError('ownership guard failed')
 return a['token']

def main():
 token=guard(); p=argparse.ArgumentParser(); p.add_argument('--output',required=True); args=p.parse_args(sys.argv[sys.argv.index('--')+1:]); out=Path(args.output).resolve()
 if not out.is_relative_to((ROOT/'output/rural-firewood-shelter').resolve()): raise ValueError('outside staging')
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8')); sources=[]
 def material(name, asset):
  m=bpy.data.materials.new(name); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value=.8
  rec=next(x for x in records['assets'] if x['asset_id']==asset)
  for suf,role,slot in [('diff','diffuse','Base Color'),('rough','roughness','Roughness'),('nor_gl','normal_opengl',None)]:
   path=ROOT/'assets/residential_quality/textures'/asset/(asset+'_'+suf+'_1k.jpg'); digest=hashlib.sha256(path.read_bytes()).hexdigest()
   if digest!=rec['maps'][role]['sha256']: raise ValueError('source mismatch '+str(path))
   sources.append({'path':path.relative_to(ROOT).as_posix(),'role':name+' '+role,'sha256':digest,'license':'CC0-1.0 Poly Haven'})
   tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(path),check_existing=True); tex.image.colorspace_settings.name='sRGB' if suf=='diff' else 'Non-Color'
   if slot: m.node_tree.links.new(tex.outputs['Color'],bs.inputs[slot])
   else:
    n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.3; m.node_tree.links.new(tex.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
  return m
 wood=material('wood','wood_planks'); concrete=material('concrete','concrete_floor_worn_001')
 metal=bpy.data.materials.new('Weathered zinc'); metal.use_nodes=True; bs=metal.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.22,.27,.25,1); bs.inputs['Metallic'].default_value=.75; bs.inputs['Roughness'].default_value=.58
 def cube(name,loc,size,mat,rotation=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); ob=bpy.context.object; ob.name=name; ob.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); ob.data.materials.append(mat)
  if mat==wood:
   # Entire face uses one photographed plank interior, never a multi-board atlas.
   uv=ob.data.uv_layers.active.data
   for face in ob.data.polygons:
    axes=sorted(range(3),key=lambda i:abs(face.normal[i]))[:2]; axes.sort(key=lambda i:size[i],reverse=True)
    for idx in face.loop_indices:
     co=ob.data.vertices[ob.data.loops[idx].vertex_index].co
     uv[idx].uv=(.08+.84*(co[axes[0]]/size[axes[0]]+.5), .635+.065*(co[axes[1]]/size[axes[1]]+.5))
  ob.rotation_euler.x=rotation
  return ob
 def slope_prism(name,x0,x1,y0,y1,lower,upper,mat):
  verts=[(x0,y0,lower(y0)),(x1,y0,lower(y0)),(x1,y1,lower(y1)),(x0,y1,lower(y1)),(x0,y0,upper(y0)),(x1,y0,upper(y0)),(x1,y1,upper(y1)),(x0,y1,upper(y1))]
  faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(mat)
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.normal_update();uv=bm.loops.layers.uv.new('UVMap')
  bounds=[max(v[i] for v in verts)-min(v[i] for v in verts) for i in range(3)]
  for f in bm.faces:
   axis=max(range(3),key=lambda i:abs(f.normal[i]));axes=[i for i in range(3) if i!=axis];axes.sort(key=lambda i:bounds[i],reverse=True)
   for loop in f.loops:
    if mat==wood:loop[uv].uv=(.08+.84*(loop.vert.co[axes[0]]-min(v[axes[0]] for v in verts))/bounds[axes[0]],.635+.065*(loop.vert.co[axes[1]]-min(v[axes[1]] for v in verts))/bounds[axes[1]])
    else:loop[uv].uv=(loop.vert.co[axes[0]],loop.vert.co[axes[1]])
  bm.to_mesh(me);bm.free();me.update();return ob
 slope=.26/1.10
 # Pads, non-overlapping runners and actual transverse header supports.
 for x in (-1,1):
  for y in (-1,1):
   tag=('e' if x>0 else 'w')+('n' if y>0 else 's')
   cube('pad_'+tag,(x*.92,y*.55,.10),(.31,.31,.20),concrete)
   slope_prism('post_'+tag,x*.92-.065,x*.92+.065,y*.55-.065,y*.55+.065,lambda yy:.20,lambda yy:1.88-slope*yy,wood)
 for x in (-.92,.92): cube('runner_'+str(x),(x,0,.26),(.13,.97,.12),wood)
 for y in (-.4,0,.4): cube('joist_'+str(y),(0,y,.36),(1.97,.11,.08),wood)
 for i in range(9): cube('deck_'+str(i),(-.76+i*.19,0,.43),(.17,1.10,.06),wood)
 # Rear and side battens butt against outer post faces; real ventilation gaps.
 for i in range(5):
  z=.62+i*.235
  cube('rear_batten_'+str(i),(0,.64,z),(1.97,.05,.105),wood)
  for x,tag in [(-1.01,'w'),(1.01,'e')]: cube('side_batten_'+tag+str(i),(x,0,z),(.05,1.23,.105),wood)
 # Rafters slope down toward back gutter.
 for y,tag in [(-.55,'front'),(.55,'rear')]:slope_prism('header_'+tag,-.985,.985,y-.065,y+.065,lambda yy:1.88-slope*yy,lambda yy:2.0-slope*yy,wood)
 for x,tag in [(-.92,'w'),(0,'mid'),(.92,'e')]:slope_prism('rafter_'+tag,x-.05,x+.05,-.74,.74,lambda yy:2.0-slope*yy,lambda yy:2.11-slope*yy,wood)
 slope_prism('roof',-1.10,1.10,-.79,.79,lambda yy:2.11-slope*yy,lambda yy:2.20-slope*yy,metal)
 # Gutter at low rear edge.
 rear_edge=2.11-slope*.79
 cube('gutter_bottom',(0,.88,rear_edge-.0375),(2.18,.18,.035),metal)
 cube('gutter_back',(0,.8025,rear_edge+.035),(2.18,.025,.11),metal)
 cube('gutter_lip',(0,.9575,rear_edge+.035),(2.18,.025,.11),metal)
 # Flush end strip touches the roof's front vertical face, no volume overlap.
 cube('front_flashing',(0,-.8075,2.155+slope*.79),(2.20,.035,.09),metal)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True)
 if guard()!=token: raise RuntimeError('ownership changed')
 out.with_suffix('.build.json').write_text(json.dumps({'sources':sources},indent=2))
if __name__=='__main__': main()
