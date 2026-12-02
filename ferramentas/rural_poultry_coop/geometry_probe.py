"""Read-only triangle probes against the existing GLB; run with Mixar -b --python."""
from pathlib import Path
import json, hashlib
ROOT=Path(__file__).resolve().parents[2]
def main():
 import bpy
 from mathutils import Vector
 from mathutils.bvhtree import BVHTree
 model=ROOT/'output/rural-poultry-coop/candidate.glb'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=str(model));bpy.context.view_layer.update()
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
 def bounds(o):
  pts=[o.matrix_world @ v.co for v in o.data.vertices]
  return [[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]
 def pick(prefix):return [o for o in objects if o.name==prefix or o.name.startswith(prefix+'.')]
 trees={o.name:BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=True) for o in objects}
 def hits(obs,origin,direction,distance):
  return [(o.name,r[3]) for o in obs if (r:=trees[o.name].ray_cast(Vector(origin),Vector(direction),distance))[0] is not None]
 front=pick('Front side wall')+pick('Front above opening')+pick('Open access door')+pick('Door hinge')
 opening=[{'x':x,'z':z,'hits':hits(front,(x,-1.7,z),(0,1,0),1)} for x in [-.25,0,.25] for z in [.9,1.2,1.5]]
 controls=[hits(front,(x,-1.7,1.2),(0,1,0),1) for x in [-.7,.7]]
 roof=[{'x':x,'y':y,'hits':hits(pick('Pitched roof'),(x,y,3),(0,0,-1),2)} for x in [-1,-.75,-.5,-.25,0,.25,.5,.75,1] for y in [-.75,0,.75]]
 support=[]
 for leg in pick('Leg'):
  b=bounds(leg);x=sum(b[0])/2;y=sum(b[1])/2
  support.append({'leg':leg.name,'pad':hits(pick('Concrete pad'),(x,y,.2),(0,0,-1),.1),'bearer':hits(pick('Floor bearer')+pick('Longitudinal bearer'),(x,y,.75),(0,0,-1),.16)})
 ramp=pick('Ramp deck')[0];rb=bounds(ramp)
 upper=[{'x':x,'y':y,'deck':hits([ramp],(x,y,1.1),(0,0,-1),.7),'floor':hits(pick('Floor'),(x,y,1.1),(0,0,-1),.7)} for x in [-.2,0,.2] for y in [-.895,-.89]]
 points=[o.matrix_world@v.co for o in objects for v in o.data.vertices];wb=[[min(p[i] for p in points),max(p[i] for p in points)] for i in range(3)]
 passed=all(not r['hits'] for r in opening) and all(controls) and all(r['hits'] for r in roof) and all(r['pad'] and r['bearer'] for r in support) and all(r['deck'] and r['floor'] for r in upper) and abs(rb[2][0])<=.0001
 report={'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'status':'PASS' if passed else 'FAIL','world_bounds_xyz':wb,'opening_grid':opening,'opening_wall_controls':controls,'roof_vertical_samples':roof,'leg_support':support,'ramp_sill_samples':upper,'ramp_lowest_z':rb[2][0],'ground_tolerance':.0001,'limitations':'Finite triangle ray samples; ramp-floor vertical overlap does not prove physical contact or collision; flat plane z=0 assumed.'}
 (ROOT/'output/rural-poultry-coop/geometry-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print('GEOMETRY',json.dumps({'status':report['status'],'hash':report['model_sha256'],'roof_misses':sum(not r['hits'] for r in roof),'sill_misses':sum(not r['deck'] or not r['floor'] for r in upper),'ramp_lowest_z':rb[2][0]}))
 if not passed:raise RuntimeError('Triangle samples failed; see geometry-report.json')
if __name__=='__main__':main()
