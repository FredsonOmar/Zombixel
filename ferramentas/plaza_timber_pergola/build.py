"""Original pergola authored locally via Mixar bpy; staging only."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','plaza_timber_pergola','31259c206e2d46e4a2588a1791500006') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'): raise ValueError('invalid claim')
def claim(): claim_data(json.loads((R/'ferramentas/plaza_timber_pergola/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 out=R/'output/plaza-timber-pergola';out.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 def mat(name,source=None,color=(.2,.2,.2),metal=0):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.78
  if source:
   for role in ('diffuse','normal_opengl','roughness'):
    r=records[source]['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=r['sha256']: raise ValueError('source changed')
    sources.append(dict(path=r['path'],sha256=h,role=role,provider='Poly Haven',license='CC0-1.0'))
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if role=='normal_opengl':
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
    else:m.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color' if role=='diffuse' else 'Roughness'])
  return m
 wood=mat('Madeira', 'wood_planks');concrete=mat('Concreto','concrete_floor_worn_001');metal=mat('Metal',color=(.13,.14,.14),metal=.65)
 def box(name,pos,size,material):
  bpy.ops.mesh.primitive_cube_add(size=1,location=pos);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
 for x in (-2.35,0,2.35):
  for y in (-1.25,1.25):
   label='%s_%s'%(x,y);box('Pad_'+label,(x,y,.09),(.48,.48,.18),concrete);box('Shoe_'+label,(x,y,.205),(.25,.25,.05),metal);box('Post_'+label,(x,y,1.395),(.20,.20,2.33),wood)
 for y in (-1.25,1.25):box('Beam_'+str(y),(0,y,2.69),(5.8,.24,.26),wood)
 for i in range(9):box('Rafter_%02d'%i,(-2.72+i*.68,0,2.89),(.14,3.5,.14),wood)
 for i in range(7):box('Slat_%02d'%i,(0,-1.5+i*.5,3.0),(5.8,.09,.08),wood)
 # Sloping brace ends cut vertically/horizontally for flush contact with post and beam.
 for x in (-2.35,0,2.35):
  for y in (-1.25,1.25):
   for s in (-1,1):
    # quadrilateral x/z profile abuts post side and beam underside
    a=x+s*.1;b=x+s*.50;z0=1.98;zt=2.56; thick=.11
    v=[(a,y-thick/2,z0),(b,y-thick/2,zt),(b-s*.18,y-thick/2,zt),(a,y-thick/2,z0+.19)];v+= [(X,y+thick/2,Z) for X,Y,Z in v]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    if s>0:faces=[tuple(reversed(f)) for f in faces]
    me=bpy.data.meshes.new('Brace');me.from_pydata(v,[],faces);me.update();o=bpy.data.objects.new('Brace_%s_%s_%s'%(x,y,s),me);bpy.context.collection.objects.link(o);o.data.materials.append(wood)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(out/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (out/'source-provenance.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
if __name__=='__main__':main()
