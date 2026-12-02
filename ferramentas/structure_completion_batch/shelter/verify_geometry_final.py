"""Targeted final shelter exported geometry sampling in Mixar."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[3];O=R/'output/structure-completion-batch/shelter';scope=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text());old=json.loads((O/'result.json').read_text());paths={(r['id'],r['state']):Path(r['glb']) for r in old['artifacts']};checks=[]
for item in scope['items']:
 if item['group']!='shelter':continue
 for state in item['states']:
  path=paths[(item['id'],state)];bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(path));bpy.context.view_layer.update();objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];digest=hashlib.sha256(path.read_bytes()).hexdigest()
  def add(label,passed,**data):checks.append(dict(id=item['id'],state=state,sha256=digest,check=label,passed=bool(passed),**data))
  if 'barricade' in item['id']:
   wanted={'stage_1':2,'stage_2':4,'stage_3':6,'broken':2}[state];add('boards or fragments count',len(objects)==wanted,count=len(objects))
   if state=='broken':
    vertices=[];polys=[]
    for o in objects:
     start=len(vertices);vertices.extend(o.matrix_world@v.co for v in o.data.vertices);polys.extend(tuple(start+i for i in f.vertices) for f in o.data.polygons)
    tree=BVHTree.FromPolygons(vertices,polys);width,height=(1.12,2.12) if item['id'].startswith('door') else (1.35,1.1);clear=0
    for x in range(15):
     for z in range(19):clear+=tree.ray_cast(Vector((width*(-.45+.9*x/14),-2,height*(.08+.84*z/18))),Vector((0,1,0)),4)[0] is None
    add('broken passage finite ray samples',clear/285>.65,clear=clear,samples=285)
  else:
   prefixes=('grounded_post',) if item['id']=='rural_timber_fence' else ('foot','buried-base foot')
   feet=[o for o in objects if o.name.startswith(prefixes)];wanted=3 if item['id']=='rural_timber_fence' and state=='corner' else 2 if item['id']=='rural_timber_fence' else 1 if item['id']=='walker_tie_post' else 4
   zs=[min((o.matrix_world@v.co).z for v in o.data.vertices) for o in feet];add('feet/post ground contact',len(zs)==wanted and all(abs(z)<.001 for z in zs),z_m=zs)
   if item['id']=='rural_timber_fence' and state=='damaged':
    fragments=[o for o in objects if o.name.startswith(('broken_rail','fallen_fragment'))];add('snapped ends non-box topology',len(fragments)==3 and all(len(o.data.vertices)>8 for o in fragments),vertex_counts=[len(o.data.vertices) for o in fragments])
report={'passed':all(r['passed'] for r in checks),'checks':checks,'limitations':['Finite rays, grounded vertices and named-part counts, not exhaustive support/collision/physics test']};(O/'final-geometry.json').write_text(json.dumps(report,indent=2));print(json.dumps({'passed':report['passed'],'checks':len(checks),'failed':[r for r in checks if not r['passed']]}));assert report['passed']
