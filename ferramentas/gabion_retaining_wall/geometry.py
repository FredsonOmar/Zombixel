"""Read-only transformed gabion support, containment and local cage-opening checks.
Mixar -b --python geometry.py -- INPUT.glb REPORT.json
No physical/structural or whole-assembly transparency certification.
"""
from pathlib import Path
import hashlib,json,re,sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
TOL=.001

def tree(tris):
 points=[Vector(p) for t in tris for p in t]
 return BVHTree.FromPolygons(points,[(i,i+1,i+2) for i in range(0,len(points),3)],all_triangles=True)
def bounds(tris):return [(min(p[k] for t in tris for p in t),max(p[k] for t in tris for p in t)) for k in range(3)]
def translated(ts,d):return [tuple(tuple(p[k]+d[k] for k in range(3)) for p in t) for t in ts]
def box(lo,hi):
 p=[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),(lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2])]
 return [tuple(p[i] for i in q) for q in [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]]

def audit(meshes,expected):
 checks=[];stone_records=[];edges=[]
 def add(name,passed,**detail):checks.append({'check':name,'passed':bool(passed),**detail})
 add('required_inventory',set(meshes)==set(expected),missing=sorted(set(expected)-set(meshes)),extra=sorted(set(meshes)-set(expected)))
 ts={n:tree(t) for n,t in meshes.items()};bb={n:bounds(t) for n,t in meshes.items()}
 add('base_ground', 'base' in bb and abs(bb['base'][2][0])<=TOL)
 for name,tris in meshes.items():
  match=re.fullmatch(r'stone_c(\d+)_x(\d+)_d(\d+)_r(\d+)',name)
  if not match:continue
  cell,col,depth,row=map(int,match.groups());b=bb[name];cx=(b[0][0]+b[0][1])/2;cy=(b[1][0]+b[1][1])/2
  # Caps authored around the column datum; sampling independent of AABB centre
  # avoids mistaking a shifted hull's belly for the small supporting foot.
  x=-1.6+(cell+(col+.5)/4)*(3.2/3);y=-.16 if depth==0 else .16
  previous='base' if row==0 else name.rsplit('_r',1)[0]+'_r'+str(row-1)
  gaps=[]
  for dx,dy in [(0,0),(.01,0),(-.01,0),(0,.01),(0,-.01)]:
   foot=ts[name].ray_cast(Vector((x+dx,y+dy,b[2][0]-.02)),Vector((0,0,1)),.05)[0]
   support=ts[previous].ray_cast(Vector((x+dx,y+dy,b[2][0]+.02)),Vector((0,0,-1)),2)[0] if previous in ts else None
   gaps.append(foot.z-support.z if foot is not None and support is not None else None)
  seated=all(g is not None and abs(g)<=TOL for g in gaps)
  add('stone_seated',seated,part=name,support=previous,samples=5,gaps_m=gaps)
  xmin=-1.6+cell*3.2/3+.009;xmax=-1.6+(cell+1)*3.2/3-.009
  inside=b[0][0]>=xmin-TOL and b[0][1]<=xmax+TOL and b[1][0]>=-.33-TOL and b[1][1]<=.33+TOL and b[2][0]>=.05-TOL and b[2][1]<=1.01+TOL
  add('stone_contained',inside,part=name,bounds=b,cell_x=[xmin,xmax])
  points=[p for t in tris for p in t]
  levels=sorted({round(p[2],5) for p in points})
  bottom=[p for p in points if abs(p[2]-b[2][0])<1e-5]
  footwidth=max(p[0] for p in bottom)-min(p[0] for p in bottom)
  add('nonprismatic_stone',len(levels)>=4 and footwidth<.7*(b[0][1]-b[0][0]),part=name,height_levels=len(levels),foot_to_belly_width=footwidth/(b[0][1]-b[0][0]))
  stone_records.append(name)
 add('stone_count',len(stone_records)==96,count=len(stone_records))
 metal=[n for n in meshes if not n.startswith('stone_')]
 adjacency={n:set() for n in metal}
 for i,a in enumerate(metal):
  for b in metal[i+1:]:
   if any(min(bb[a][k][1],bb[b][k][1])<max(bb[a][k][0],bb[b][k][0])-TOL for k in range(3)):continue
   touching=bool(ts[a].overlap(ts[b]))
   if not touching:
    touching=any(ts[b].find_nearest(Vector(p),TOL)[0] is not None for t in meshes[a] for p in t)
   if touching:adjacency[a].add(b);adjacency[b].add(a);edges.append([a,b])
 reached={'base'};todo=['base']
 while todo:
  for n in adjacency.get(todo.pop(),set())-reached:reached.add(n);todo.append(n)
 for name in metal:add('cage_connected_to_base',name in reached,part=name)
 # Local face slabs deliberately exclude rock fill. The complete wire cage,
 # including separators, remains a possible blocker within each slab.
 cage=tree([t for n,tris in meshes.items() if n!='base' and not n.startswith('stone_') for t in tris])
 clear=[];solid=[]
 for sign in (-1,1):
  for cell in range(3):
   for j in (1,3,5,7):
    x=-1.6+(cell*8+j+.5)*3.2/24
    for k in (1,3,5,7):
     z=.05+(k+.5)*.98/8;p=Vector((x,sign*.38,z));d=Vector((0,-sign,0));clear.append(cage.ray_cast(p,d,.06)[0] is None)
    p=Vector((x,sign*.38,.05+4*.98/8));solid.append(cage.ray_cast(p,Vector((0,-sign,0)),.06)[0] is not None)
 for i in (0,1,2,3):
  x=-1.6+i*3.2/3
  for j in (0,2):
   y=-.35+(j+.5)*.7/5
   for k in (1,3,5,7):
    z=.05+(k+.5)*.98/8;clear.append(cage.ray_cast(Vector((x-.03,y,z)),Vector((1,0,0)),.06)[0] is None)
 for j in (1,5,9,13,17,21):
  x=-1.6+(j+.5)*3.2/24
  for k in (0,2):
   y=-.35+(k+.5)*.7/5;clear.append(cage.ray_cast(Vector((x,y,1.06)),Vector((0,0,-1)),.06)[0] is None)
 add('local_cage_openings',all(clear) and all(solid),clear_samples=len(clear),blocked_samples=sum(not x for x in clear),surrounding_wire_hits=sum(solid),required_wire_hits=len(solid),scope='Local 0.06m face slabs through cage only; stones intentionally excluded, not whole-wall transparency')
 return {'passed':all(c['passed'] for c in checks),'checks':checks,'raw_contact_edges':edges,'tolerance_m':TOL,'limitations':'Finite cap support rays; containment within conservative rectangular cell interiors. Connectivity is an observed contact graph, not strength/watertightness. Cage openings scoped locally excluding stone fill. Contact edges are not a volume-intersection clearance proof.'}

def main():
 args=sys.argv[sys.argv.index('--')+1:];assert len(args)==2
 source=Path(args[0]);report=Path(args[1]);expected_sha=hashlib.sha256(source.read_bytes()).hexdigest()
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(source));bpy.context.view_layer.update();meshes={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  o.data.calc_loop_triangles();meshes[o.name]=[tuple(tuple(o.matrix_world@o.data.vertices[i].co) for i in t.vertices) for t in o.data.loop_triangles]
 result=audit(meshes,meshes);controls={}
 for kind,part,d,expected in [('raised_stone','stone_c0_x0_d0_r0',(0,0,.04),'stone_seated'),('stone_outside','stone_c0_x0_d0_r0',(4,0,0),'stone_contained'),('detached_frame','top_long',(0,0,.2),'cage_connected_to_base')]:
  mutated=dict(meshes);mutated[part]=translated(mutated[part],d);r=audit(mutated,meshes);controls[kind]=not r['passed'] and any(c['check']==expected and not c['passed'] for c in r['checks'])
 mutated=dict(meshes);mutated['negative_front_cap']=box((-1.61,-.36,.05),(1.61,-.34,1.03));r=audit(mutated,meshes);controls['filled_cage_face']=any(c['check']=='local_cage_openings' and not c['passed'] for c in r['checks'])
 result.update(sha256=expected_sha,negative_controls=controls,passed=result['passed'] and all(controls.values()),geometry_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 assert hashlib.sha256(source.read_bytes()).hexdigest()==expected_sha
 report.write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps({'passed':result['passed'],'sha256':expected_sha,'failed':[c for c in result['checks'] if not c['passed']],'controls':controls,'checks':len(result['checks'])},indent=2));raise SystemExit(0 if result['passed'] else 1)
if __name__=='__main__':main()
