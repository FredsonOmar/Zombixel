"""GLB-reimported Mixar inspection; never changes the canonical model."""
from pathlib import Path
import hashlib
import importlib.util
import json
import bpy
from mathutils import Vector

R=Path(__file__).resolve().parents[2]
O=R/'output/park-drinking-fountain'
G=O/'corrected.glb'
P=O/'renders'
P.mkdir(exist_ok=True)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    spec=importlib.util.spec_from_file_location('halfpipe_render_guard',R/'ferramentas/park_drinking_fountain/build.py')
    build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build);build.claim()
    digest=sha(G); audit=json.loads((O/'corrected-audit.json').read_text())
    assert audit['sha256']==digest and audit['status']=='PASS'
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(G))
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(objs)==len(audit['geometry_evidence']['instances'])
    points=[o.matrix_world@Vector(corner) for o in objs for corner in o.bound_box]
    scene=bpy.context.scene
    # Verified Mixar API first; newer installed builds expose EEVEE_NEXT instead.
    try:scene.render.engine='BLENDER_EEVEE'
    except TypeError:scene.render.engine='BLENDER_EEVEE_NEXT'
    if hasattr(scene,'eevee') and hasattr(scene.eevee,'taa_render_samples'):scene.eevee.taa_render_samples=32
    scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.render.resolution_x=1000;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.38,.40,.43,1)
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.65
    bpy.ops.mesh.primitive_plane_add(size=10000,location=(0,0,-.01));ground=bpy.context.object
    mat=bpy.data.materials.new('Inspection ground');mat.diffuse_color=(.31,.32,.33,1);ground.data.materials.append(mat)
    def light(pos,power,size):
        bpy.ops.object.light_add(type='AREA',location=pos);ob=bpy.context.object;ob.data.energy=power;ob.data.shape='DISK';ob.data.size=size
        ob.rotation_euler=(Vector((0,0,1.5))-ob.location).to_track_quat('-Z','Y').to_euler()
    light((2,-6,9),1500,7);light((-6,1,6),1100,6);light((3,7,7),1500,6)
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=10000
    views=[('geral',(3,-4,3),(0,0,.5),None),('oposto',(3,4,.26),(0,0,.50),None),('elevado',(2,-2,9),(0,0,.5),None),('junta',(.65,1.1,1.55),(0,.29,.95),.32)]
    records=[]
    for name,pos,target,scale in views:
        build.claim();assert sha(G)==digest
        ground.hide_render=(name=='oposto') # low-angle inspection avoids foreground plane occlusion
        cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
        if scale is None:
            projected=[cam.matrix_world.inverted()@p for p in points]
            width=max(p.x for p in projected)-min(p.x for p in projected);height=max(p.y for p in projected)-min(p.y for p in projected)
            cam.data.ortho_scale=max(width,height)*1.18
        else:cam.data.ortho_scale=scale
        path=P/(name+'.png');scene.render.filepath=str(path)
        assert bpy.ops.render.render(write_still=True,scene=scene.name)=={'FINISHED'}
        # Decode freshly written PNG through the application's image decoder.
        decoded=bpy.data.images.load(str(path),check_existing=False)
        assert decoded.size[0]==1000 and decoded.size[1]==1000
        assert len(decoded.pixels)>0
        bpy.data.images.remove(decoded)
        records.append({'view':name,'path':path.relative_to(R).as_posix(),'sha256':sha(path),'glb_sha256':digest,'render_script_sha256':sha(Path(__file__)),'renderer':'Mixar '+scene.render.engine,'inspection_only':True,'camera':{'position':list(pos),'target':list(target),'ortho_scale':cam.data.ortho_scale}})
        (P/'renders.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print('RENDER_OK',len(records),digest,scene.render.engine)

if __name__=='__main__':main()
