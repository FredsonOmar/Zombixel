"""Original, static concrete halfpipe; local staging only. Blender axes X length Y width Z up."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','concrete_skate_halfpipe','8bdde118a1464bb3b02ada1a2160a060') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'): raise ValueError('invalid claim')
def claim(): claim_data(json.loads((R/'ferramentas/concrete_skate_halfpipe/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 O=R/'output/concrete-skate-halfpipe';O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 concrete=bpy.data.materials.new('Worn concrete');concrete.use_nodes=True;p=concrete.node_tree.nodes.get('Principled BSDF')
 for role in ('diffuse','normal_opengl','roughness'):
  r=records['concrete_floor_worn_001']['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
  if h!=r['sha256']:raise ValueError('source changed')
  sources.append(dict(path=r['path'],sha256=h,role=role,provider='Poly Haven',license='CC0-1.0',note='worn concrete approximation'))
  t=concrete.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
  if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
  if role=='normal_opengl':
   n=concrete.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;concrete.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);concrete.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  else:concrete.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color' if role=='diffuse' else 'Roughness'])
 metal=bpy.data.materials.new('Dark steel');metal.use_nodes=True;p=metal.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.065,.072,.075,1);p.inputs['Metallic'].default_value=.8;p.inputs['Roughness'].default_value=.4
 # Single continuous closed solid; curved surfaces sampled smoothly, flat center and end decks.
 xs=[-4,-3.35]+[-3.35+i*2.25/20 for i in range(1,21)]+[1.1]+[1.1+i*2.25/20 for i in range(1,21)]+[4]
 def height(x):
  d=max(0,abs(x)-1.1);return .25+1.25*(min(d,2.25)/2.25)**2
 verts=[(x,y,height(x)) for y in (-2,2) for x in xs]+[(-4,-2,0),(4,-2,0),(-4,2,0),(4,2,0)]
 n=len(xs);faces=[]
 for i in range(n-1):faces.append((i,i+1,n+i+1,n+i))
 faces.extend([tuple(list(range(n-1,-1,-1))+[2*n,2*n+1]),tuple(list(range(n,2*n))+[2*n+3,2*n+2]),(2*n,2*n+2,2*n+3,2*n+1),(0,n,2*n+2,2*n),(n-1,2*n+1,2*n+3,2*n-1)])
 mesh=bpy.data.meshes.new('Continuous concrete');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('Concrete_body',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(concrete)
 def cylinder(name,a,b,r):
  mid=(Vector(a)+Vector(b))/2;v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=mid);o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(metal)
 for sign,label in [(-1,'Left'),(1,'Right')]:
  cylinder('Coping_'+label,(sign*3.35,-2,1.56),(sign*3.35,2,1.56),.06)
  for j,y in enumerate((-1.75,0,1.75)):
   cylinder('Guard_post_'+label+'_'+str(j),(sign*3.82,y,1.5),(sign*3.82,y,2.35),.035)
  cylinder('Guard_rail_'+label,(sign*3.82,-1.75,2.35),(sign*3.82,1.75,2.35),.035)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   axis=max(range(3),key=lambda i:abs(poly.normal[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
if __name__=='__main__':main()
