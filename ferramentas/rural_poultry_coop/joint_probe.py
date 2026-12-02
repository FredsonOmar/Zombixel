"""Triangle-level ridge and ramp/floor joint probes on imported candidate."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def main():
 import bpy
 from mathutils import Vector
 from mathutils.bvhtree import BVHTree
 out=ROOT/'output/rural-poultry-coop';model=out/'candidate.glb'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(model));bpy.context.view_layer.update()
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 def select(n):return [o for o in objs if o.name==n or o.name.startswith(n+'.')]
 def tree(o):return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=True,epsilon=0)
 trees={o.name:tree(o) for o in objs}
 ramp=select('Ramp deck')[0];floor=select('Floor')[0]
 overlap=trees[ramp.name].overlap(trees[floor.name])
 roofs=select('Pitched roof')+select('Ridge closure')
 gables=select('Closed gable')
 gable_overlaps={g.name:sum(len(trees[g.name].overlap(trees[r.name])) for r in roofs) for g in gables}
 # Horizontal ray through front gable, just forward of gable surface, penetrates slab ends where present.
 samples=[]
 for x in [-.015,0,.015]:
  for z in [2.205,2.215,2.225]:
   hits=[]
   for o in roofs:
    hit=trees[o.name].ray_cast(Vector((x,-1.2,z)),Vector((0,1,0)),.3)
    if hit[0] is not None:hits.append(o.name)
   samples.append({'x':x,'z':z,'hits':hits})
 result={'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'ramp_floor_triangle_pairs':len(overlap),'gable_roof_triangle_pairs':gable_overlaps,'ridge_front_samples':samples,'status':'PASS' if overlap and len(gable_overlaps)==2 and all(gable_overlaps.values()) and all(s['hits'] for s in samples) else 'FAIL','limitations':'Finite triangle intersections and sample rays; no physics/collision certification.'}
 (out/'joint-report.json').write_text(json.dumps(result,indent=2)+'\n');print('JOINT',json.dumps(result))
 if result['status']!='PASS':raise RuntimeError('Joint test failed')
if __name__=='__main__':main()
