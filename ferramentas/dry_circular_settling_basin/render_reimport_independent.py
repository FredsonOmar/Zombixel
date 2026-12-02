import bpy, math, json, hashlib, os, sys, traceback
from mathutils import Vector

ROOT = r'C:\Projects\jogo godot 2'
MODEL = os.path.join(ROOT, 'output', 'dry-circular-settling-basin', 'raw-build', 'basin_a.glb')
OUT = os.path.join(ROOT, 'output', 'dry-circular-settling-basin', 'renders-independent-reimport-v2')
os.makedirs(OUT, exist_ok=True)
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()
def points(objects):
    return [o.matrix_world @ Vector(p) for o in objects for p in o.bound_box]
def bounds(objects):
    p=points(objects)
    return Vector(tuple(min(q[i] for q in p) for i in range(3))), Vector(tuple(max(q[i] for q in p) for i in range(3)))
def aim(obj, target):
    obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name, pos, energy, size, target):
    data=bpy.data.lights.new(name,'AREA'); data.energy=energy; data.shape='DISK'; data.size=size
    ob=bpy.data.objects.new(name,data); bpy.context.collection.objects.link(ob); ob.location=pos; aim(ob,target)
try:
    if not os.path.isfile(MODEL): raise FileNotFoundError(MODEL)
    initial=sha(MODEL)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=MODEL)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not meshes: raise RuntimeError('Reimport produced no mesh objects')
    lo,hi=bounds(meshes); center=(lo+hi)/2; extent=hi-lo; scale=max(extent)
    print('REIMPORTED MESHES', [(o.name, list(bounds([o])[0]), list(bounds([o])[1])) for o in meshes], flush=True)
    if scale<=0: raise RuntimeError('zero model extent')
    scene=bpy.context.scene
    scene.render.engine='CYCLES'; scene.cycles.samples=32
    scene.render.resolution_x=1200; scene.render.resolution_y=1200; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
    scene.world.color=(0.22,0.22,0.22)
    light('Key',center+Vector((1,-2,3))*scale,180*scale*scale,scale*1.8,center)
    light('Fill',center+Vector((-2,1,2))*scale,100*scale*scale,scale*2,center)
    data=bpy.data.cameras.new('InspectionCamera'); camera=bpy.data.objects.new('InspectionCamera',data); bpy.context.collection.objects.link(camera); scene.camera=camera; data.type='ORTHO'
    views=[('whole',Vector((1,-1,0.85)),center,scale*1.8),('opposite',Vector((-1,-0.35,0.85)),center,scale*1.8),('elevated',Vector((0.4,-0.55,1.8)),center,scale*1.8)]
    candidates=[o for o in meshes if any(w in o.name.lower() for w in ('beam','bridge','walkway','girder','travessa','ponte'))]
    if not candidates: raise RuntimeError('Cannot identify beam objects by name for beam-wall detail; inspect mesh list and refine capture')
    blo,bhi=bounds(candidates); beamcenter=(blo+bhi)/2
    # Detail targets an outer end of the longest horizontal beam axis and nearby wall.
    axis=0 if (bhi.x-blo.x)>=(bhi.y-blo.y) else 1
    target=beamcenter.copy(); target[axis]=bhi[axis]; target.z=bhi.z
    views.append(('detail',Vector((1,-1,1.15)),target,scale*0.42))
    images={}
    for name,direction,target,ortho in views:
        camera.location=target+direction.normalized()*scale*3; aim(camera,target); data.ortho_scale=ortho; data.clip_end=scale*20+100
        path=os.path.join(OUT,name+'.png'); scene.render.filepath=path; bpy.ops.render.render(write_still=True)
        images[name]={'path':path,'sha256':sha(path),'camera_location':list(camera.location),'target':list(target),'ortho_scale':ortho}
    if sha(MODEL)!=initial: raise RuntimeError('Model changed during rendering')
    manifest={'model':MODEL,'model_sha256':initial,'renderer_script':__file__,'renderer_script_sha256':sha(__file__),'images':images,'beam_candidates':[o.name for o in candidates]}
    with open(os.path.join(OUT,'manifest.json'),'w',encoding='utf8') as f: json.dump(manifest,f,indent=2)
    print('SUCCESS',json.dumps(manifest),flush=True)
except Exception:
    traceback.print_exc(); raise
