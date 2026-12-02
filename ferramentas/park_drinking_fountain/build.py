"""Original dry park drinking fountain. Z-up metres, analytic materials.
Inventory/support graph: ground > concrete pad > mineral pedestal > revolved
stainless bowl; bowl rim > cosmetic spout foot > spout cap. Integral central
floor recess is part of bowl mesh; there is no water or functional plumbing.
"""
from pathlib import Path
import json, math
R=Path(__file__).resolve().parents[2]; O=R/'output/park-drinking-fountain'
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('park_drinking_fountain','water-tower-footbridge-continuous-structures','1527e51f1b064abbacfd6e7a9134bdb5') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership mismatch')
def claim():claim_data(json.loads((R/'ferramentas/park_drinking_fountain/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim();O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(n,c,metal,rough):
  m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 stone=mat('mineral pedestal',(.39,.40,.37),0,.86);steel=mat('satin steel bowl',(.36,.39,.39),.78,.35);spout=mat('dark metal spout',(.16,.18,.18),.75,.4)
 def box(n,lo,hi,m):
  loc=tuple((a+b)/2 for a,b in zip(lo,hi));size=tuple(b-a for a,b in zip(lo,hi));assert min(size)>0
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 box('pad',(-.32,-.32,0),(.32,.32,.075),stone)
 box('pedestal',(-.14,-.14,.075),(.14,.14,.825),stone)
 # Profile walks from bottom axis outward, over rounded rim and inward to recessed drain.
 profile=[(0,.825),(.20,.825),(.24,.831),(.275,.847),(.30,.87),(.315,.90),(.318,.915),(.314,.925),(.305,.93),(.295,.928),(.287,.92),(.283,.908),(.278,.89),(.265,.876),(.24,.865),(.19,.859),(.10,.858),(.045,.858),(.038,.856),(.035,.851),(0,.851)]
 N=64; verts=[]
 for r,z in profile:
  for i in range(N):
   a=2*math.pi*i/N;verts.append((r*math.cos(a),r*math.sin(a),z))
 faces=[]
 for j in range(len(profile)-1):
  r0,r1=profile[j][0],profile[j+1][0]
  for i in range(N):
   k=(i+1)%N
   if r0==0: faces.append((j*N+i,(j+1)*N+k,(j+1)*N+i))
   elif r1==0: faces.append((j*N+i,j*N+k,(j+1)*N+i))
   else:faces.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
 # collapse duplicated poles before normal calculation
 me=bpy.data.meshes.new('closed bowl');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new('bowl with integral recessed drain',me);bpy.context.collection.objects.link(o);o.data.materials.append(steel)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 box('spout foot',(-.024,.293,.923),(.024,.316,.985),spout)
 box('spout cap',(-.024,.265,.985),(.024,.316,1.005),spout)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]\n',encoding='utf8')
if __name__=='__main__':main()
