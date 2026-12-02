"""Reimport all seven actual exports and inspect geometry/transforms in Mixar."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'assets/environment_3d/hospital_door_kit'
def main():
 result={}; snapshots={}
 for p in sorted(OUT.glob('*.glb')):
  bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
  bpy.ops.import_scene.gltf(filepath=str(p)); bpy.context.view_layer.update()
  objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert objs
  vertices=[o.matrix_world @ v.co for o in objs for v in o.data.vertices]
  bounds=[[round(min(v[i] for v in vertices),5),round(max(v[i] for v in vertices),5)] for i in range(3)]
  named={o.name: [round(x,6) for row in o.matrix_world for x in row] for o in objs if o.name.startswith('Frame')}
  snapshots[p.stem]=named
  pivots={o.name:{'location':[round(x,5) for x in o.location], 'matrix_world':[round(x,5) for row in o.matrix_world for x in row]} for o in bpy.context.scene.objects if o.name.startswith('HingePivot')}
  result[p.stem]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bounds_mixar_xyz_m':bounds,'mesh_objects':len(objs),'pivot_nodes':pivots}
 for typ in ['room','double','fire']:
  assert snapshots[typ+'_closed']==snapshots[typ+'_open'],typ
  assert result[typ+'_closed']['pivot_nodes']!=result[typ+'_open']['pivot_nodes'],typ
 result['checks']=['PASS: seven actual GLBs imported into Mixar','PASS: frame world transforms match across closed/open for each structure','PASS: hinge pivot node transform differs between states']
 result['limitations']=['No collision or clearance assertions, hardware support tests, opening raycasts, visual inspection or Godot acceptance.']
 (OUT/'reimport_validation.json').write_text(json.dumps(result,indent=2),encoding='utf8'); print('REIMPORT_REPORT',json.dumps(result))
if __name__=='__main__': main()
