"""Per-asset L-camera adapter; keep shared renderer/lifecycle unchanged.
Two views per invocation; merge only records tied to the same exact GLB hash.
"""
import importlib.util, json, os, hashlib
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('housing_render',root/'ferramentas/soviet_housing/render.py')
render=importlib.util.module_from_spec(spec);spec.loader.exec_module(render)
render.OUT=root/'output/soviet-housing-corner'
variant=os.environ['CORNER_CONDITION']
if variant not in ('conservado','envelhecido'): raise ValueError(variant)
choices=[name for name in ('frente','traseira','cobertura','cobertura_detalhe') if name in os.environ.get('CORNER_VIEWS','frente,cobertura').split(',')]
if not choices:raise ValueError('No recognized corner view')
for key in ('HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):
    os.environ.pop(key,None)
os.environ['HOUSING_VIEWS']=','.join(choices)
original_aim=render.aim
camera_records=[]

def aim(obj,target):
    if obj.type!='CAMERA':
        return original_aim(obj,target)
    name=choices[len(camera_records)]
    center=Vector((14.4,-12.9,8.0))
    direction={'frente':Vector((1,-1,.35)),'traseira':Vector((-1,1,.4)),'cobertura':Vector((1,-1,1.1)),'cobertura_detalhe':Vector((1,-1,.50))}[name]
    target=Vector((9,-9,9.0)) if name=='cobertura_detalhe' else center
    distance=30 if name=='cobertura_detalhe' else 65
    direction.normalize()
    for attempt in range(24):
        obj.location=target+direction*distance
        original_aim(obj,target)
        bpy.context.view_layer.update()
        points=[ob.matrix_world@Vector(corner) for ob in bpy.context.scene.objects if ob.type=='MESH' and not ob.name.startswith('Plane') for corner in ob.bound_box]
        projected=[world_to_camera_view(bpy.context.scene,obj,p) for p in points]
        fits=all(.04<=p.x<=.96 and .04<=p.y<=.96 and p.z>0 for p in projected)
        if name=='cobertura_detalhe' or fits:break
        distance*=1.08
    else:raise RuntimeError('Cannot frame complete L model')
    camera_records.append({'view':name,'camera_xyz':list(obj.location),'target_xyz':list(target),'whole_model_in_frame':fits if name!='cobertura_detalhe' else None})

render.aim=aim
result=render.render_variant('esquina_l_'+variant,comparison_width=45)
for row,actual in zip(result['renders'],camera_records):
    if row['view']!=actual['view']:raise RuntimeError('Camera label mismatch')
    row.update(actual)
path=render.OUT/('render-'+variant+'.json')
if path.exists():
    previous=json.loads(path.read_text(encoding='utf-8'))
    if previous.get('model_sha256')==result['model_sha256']:
        prior={row['view']:row for row in previous['renders']}
        for row in prior.values():
            if hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Previous image changed')
        for row in result['renders']:prior[row['view']]=row
        result['renders']=[prior[key] for key in ('frente','traseira','cobertura','cobertura_detalhe') if key in prior]
path.write_text(json.dumps(result,indent=2),encoding='utf8')
