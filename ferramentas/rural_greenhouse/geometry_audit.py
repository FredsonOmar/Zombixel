"""Bounded geometric ray samples against the reimported GLB, not certification."""
from pathlib import Path
import bpy,json,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];model=ROOT/'assets/environment_3d/rural_greenhouse/estufa_rural.glb'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(model))
bpy.context.view_layer.update(); dep=bpy.context.evaluated_depsgraph_get();meshes=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 eo=o.evaluated_get(dep);me=eo.to_mesh(); verts=[o.matrix_world@v.co for v in me.vertices];polys=[list(p.vertices) for p in me.polygons]
 if polys:meshes.append((o.name,o.active_material.name if o.active_material else '',BVHTree.FromPolygons(verts,polys)))
 eo.to_mesh_clear()
def hit(origin,direction,distance,filter):
 hits=[]
 for name,mat,bvh in meshes:
  if not filter(name,mat):continue
  p,n,i,d=bvh.ray_cast(Vector(origin),Vector(direction),distance)
  if p is not None:hits.append((d,name,mat))
 return sorted(hits)
results=[]
def sample(label,origin,direction,distance,filter,expect):
 h=hit(origin,direction,distance,filter);ok=bool(h)==expect;results.append({'label':label,'origin':origin,'direction':direction,'distance':distance,'expected_hit':expect,'hits':h[:3],'passed':ok})
for y in [-3.65,-1.65,.35,2.35]:
 for z in [.9,1.9]:
  sample('side glass', [2.6,y,z],[-1,0,0],.3,lambda n,m:'Glass' in m,True)
  sample('no opaque shell immediately behind glass',[2.49,y,z],[-1,0,0],.18,lambda n,m:'Glass' not in m,False)
for y in [-4,-2,0,2,4]:
 for x in [-2.45,2.45]:
  sample('portal base on concrete',[x,max(-3.98,min(3.98,y)),.39],[0,0,-1],.08,lambda n,m:'Concrete' in m,True)
# open flap occupies raised surface while original roof plane has no pane underneath.
sample('vent raised glass',[.8,1.5,3.4],[0,0,-1],.14,lambda n,m:'Glass' in m,True)
sample('vent aperture below raised glass',[.8,1.5,3.24],[0,0,-1],.10,lambda n,m:True,False)
result={'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'samples':results,'passed':all(x['passed'] for x in results),'limitations':'Finite rays only; no structural engineering, full coverage or collision certification. Roof slope from modeled eave 2.4m and ridge 3.6m across half-width 2.45m.'}
path=ROOT/'output/rural-greenhouse/geometry-samples.json';path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('GEOMETRY_SAMPLES',len(results),'passed',result['passed']);assert result['passed']
