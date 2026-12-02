"""Four EEVEE renders of the reimported staged slatted-granary GLB only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/rural-slatted-granary'
VIEWS=('whole','opposite','top','detail')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
    claim=ROOT/'ferramentas/rural_slatted_granary/ownership.json';d=json.loads(claim.read_text(encoding='utf8'))
    if d.get('id')!='rural_slatted_granary' or d.get('owner')!='fountain-follow-on-slatted-granary':raise ValueError('Claim mismatch')
    if OUT.is_symlink() or OUT.resolve().parent!=(ROOT/'output').resolve():raise ValueError('Unsafe staging')
    for name in ('granary_a.glb','render-report.json')+tuple(v+'.png' for v in VIEWS):
        p=OUT/name
        if p.is_symlink() or p.resolve().parent!=OUT.resolve():raise ValueError('Unsafe output')
    return claim

def main():
    claim=guard();model=OUT/'granary_a.glb';h=sha(model);script=sha(Path(__file__));claimhash=sha(claim)
    gates={}
    for name,key,value in [('geometry-report.json','passed',True),('resource-report.json','status','pass'),('normal-report.json','pass',True),('determinism.json','passed',True)]:
        p=OUT/name;r=json.loads(p.read_text(encoding='utf8'));assert r[key]==value and r['sha256']==h,name;gates[name]=sha(p)
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(model))
    scene=bpy.context.scene;objects=[o for o in scene.objects if o.type=='MESH'];assert len(objects)==87
    points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=32
    scene.render.resolution_x=scene.render.resolution_y=1100;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.7;scene.view_settings.gamma=1
    scene.world=bpy.data.worlds.new('Neutral granary inspection');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.22,.24,.26,1);bg.inputs['Strength'].default_value=.7
    center=Vector((0,0,1.65))
    for name,pos,power,size in [('key',(3,5,7),1200,5),('fill',(-5,2,4),950,5),('rear',(2,-5,6),1300,5)]:
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
        ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Granary inspection');data.type='ORTHO';data.clip_start=.05;data.clip_end=50
    camera=bpy.data.objects.new('Granary inspection',data);scene.collection.objects.link(camera);scene.camera=camera
    views=[('whole',(5,7,4.6),(0,0,1.65),5.3),('opposite',(-6,-7,4.0),(0,0,1.65),5.3),('top',(3,-4,10),(0,0,1.65),5.5),('detail',(4.6,2.3,2.90),(1.23,.40,2.83),1.95)]
    records={}
    for name,pos,target,scale in views:
        guard();assert sha(model)==h and sha(Path(__file__))==script and sha(claim)==claimhash
        camera.location=pos;target=Vector(target);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();data.ortho_scale=scale
        bpy.context.view_layer.update()
        projected=[world_to_camera_view(scene,camera,p) for p in points]
        bounds={'min':[min(p[i] for p in projected) for i in (0,1)],'max':[max(p[i] for p in projected) for i in (0,1)]}
        if name!='detail':assert all(.04<=p.x<=.96 and .04<=p.y<=.96 and p.z>0 for p in projected),(name,bounds)
        path=OUT/(name+'.png');scene.render.filepath=str(path);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        records[name]=dict(file=path.name,sha256=sha(path),source_sha256=h,camera=list(camera.location),target=list(target),ortho_scale=scale,projected_assembly_bounds=bounds,crop_intent='inclined eave wedge, roof lower plane, gable ridge post and side slat upper rail' if name=='detail' else 'complete assembly')
    guard();assert sha(model)==h and sha(Path(__file__))==script and sha(claim)==claimhash
    report=dict(status='complete',source_sha256=h,script_sha256=script,claim_sha256=claimhash,images={n:r['sha256'] for n,r in records.items()},view_records=records,resolution=[1100,1100],samples=32,engine=scene.render.engine,imported_meshes=len(objects),qa_report_hashes=gates,presentation='Reimported model; neutral world and three area lights, no terrain or additional model geometry; intentional structural detail crop.',visual_approval='pending; technical inspection only')
    (OUT/'render-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
