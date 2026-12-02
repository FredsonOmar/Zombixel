"""Triangle rays against the actual reimported GLB; finite samples, not collision certification."""
from pathlib import Path
import bpy,json,hashlib,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2]; M=R/'assets/environment_3d/local_railway_station/estacao_ferroviaria.glb'; O=R/'output/local-railway-station'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(M));bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
def tree(prefix):
 vs=[];fs=[]
 for o in objects:
  if o.name.startswith(prefix):
   offset=len(vs);vs.extend([o.matrix_world@v.co for v in o.data.vertices]);fs.extend([tuple(offset+i for i in p.vertices) for p in o.data.polygons])
 if not fs:raise RuntimeError('Missing '+prefix)
 return BVHTree.FromPolygons(vs,fs)
wall=tree('Parede frontal');roof=tree('Agua espessa');gable=tree('Empena fechada');rear=tree('Parede posterior')
rays=[]
for x0 in (-2.75,2.75):
 for dx in (-.5,0,.5):
  for z in (1.4,1.83,2.25):
   p=Vector((x0+dx,-2.3,z));hit=wall.ray_cast(p,Vector((0,1,0)),.6);rays.append({'window':x0,'x':x0+dx,'z':z,'hit':hit[0] is not None})
support=[]
for x in (-4.45,-4.35,4.35,4.45):
 for y in (-1.8,-1.0,-.2,.2,1,1.8):
  z=4.42-.6*abs(y);base=gable.ray_cast(Vector((x,y,z+.01)),Vector((0,0,-1)),.03)[0];hit=roof.ray_cast(base-Vector((0,0,.01)),Vector((0,0,1)),.03) if base else (None,None,None,None);dist=hit[3];support.append({'part':'gable','x':x,'y':y,'support_z':base.z if base else None,'distance':dist,'ok':dist is not None and abs(dist-.01)<.0001})
for x in (-4,-2,0,2,4):
 for y in (-1.99999,1.99999):
  base=(wall if y<0 else rear).ray_cast(Vector((x,y,3.24)),Vector((0,0,-1)),.04)[0];hit=roof.ray_cast(base-Vector((0,0,.01)),Vector((0,0,1)),.03) if base else (None,None,None,None);dist=hit[3];support.append({'part':'wall edge','x':x,'y':y,'support_z':base.z if base else None,'distance':dist,'ok':dist is not None and abs(dist-.01)<.0001})
result={'sha256':hashlib.sha256(M.read_bytes()).hexdigest(),'windows_clear':all(not v['hit'] for v in rays),'roof_support_pass':all(v['ok'] for v in support),'window_rays':rays,'roof_rays':support,'tolerance_m':.0001,'limitations':'Finite sampled rays; no exhaustive closure, overlap, physics or structural safety.'}
name='geometry-red.json' if '--red' in sys.argv else 'geometry-check.json';(O/name).write_text(json.dumps(result,indent=2)+'\n');print('GEOMETRY',json.dumps(result));
if '--red' not in sys.argv and not(result['windows_clear'] and result['roof_support_pass']):raise RuntimeError('Geometry check failed')
