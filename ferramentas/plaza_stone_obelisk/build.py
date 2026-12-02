"""Original locally authored obelisk; staging only."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','plaza_stone_obelisk','bb1b818f711d4c989fdc9bfa85d842d2') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'): raise ValueError('invalid claim')
def claim(): claim_data(json.loads((R/'ferramentas/plaza_stone_obelisk/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 O=R/'output/plaza-stone-obelisk'; O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 m=bpy.data.materials.new('Sober mineral stone');m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.82
 for role in ('diffuse','normal_opengl','roughness'):
  r=records['concrete_floor_worn_001']['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
  if h!=r['sha256']: raise ValueError('source changed')
  sources.append(dict(path=r['path'],sha256=h,role=role,provider='Poly Haven',license='CC0-1.0',note='concrete approximation for mineral stone'))
  t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
  if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
  if role=='normal_opengl':
   n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  else:m.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color' if role=='diffuse' else 'Roughness'])
 def loft(name,rings):
  # Rings ascend, square corners counter-clockwise. A zero-width final ring is a true apex.
  verts=[]
  for z,r in rings:
   if r==0:verts.append((0,0,z))
   else:verts.extend([(-r,-r,z),(r,-r,z),(r,r,z),(-r,r,z)])
  faces=[(3,2,1,0)]; idx=0
  for k in range(len(rings)-1):
   a=idx;idx+=4
   if rings[k+1][1]==0:
    for j in range(4):faces.append((a+j,a+(j+1)%4,idx))
   else:
    for j in range(4):faces.append((a+j,a+(j+1)%4,idx+(j+1)%4,idx+j))
  if rings[-1][1]!=0:faces.append(tuple(idx+j for j in range(4)))
  me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(m)
 loft('Base',[(0,1.25),(.18,1.25)])
 loft('Step',[(.18,1.08),(.38,1.08)])
 loft('Pedestal',[(.38,.83),(.95,.83)])
 loft('Cap',[(.95,.92),(1.13,.92)])
 # Continuous tapered shaft: a narrow V score is part of the same watertight shell.
 def rad(z):return .65-(z-1.13)*(.28/4.47)
 rings=[(1.13,rad(1.13))]
 for z in (2.05,2.92,3.79,4.66,5.35):
  rings.extend([(z-.018,rad(z-.018)),(z,rad(z)-.014),(z+.018,rad(z+.018))])
 rings.append((5.6,rad(5.6)));loft('Shaft',rings)
 loft('Tip',[(5.6,.37),(6.0,0)])
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=poly.normal;axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
if __name__=='__main__':main()
