"""Four EEVEE renders of the exact reimported flume GLB; no mesh edits."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/elevated-irrigation-flume'
VIEWS=('whole','opposite','top','detail')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
    claim=ROOT/'ferramentas/elevated_irrigation_flume/ownership.json';d=json.loads(claim.read_text(encoding='utf8'))
    if d.get('id')!='elevated_irrigation_flume' or d.get('owner')!='fountain-follow-on-irrigation-flume':raise ValueError('Claim mismatch')
    if OUT.is_symlink() or OUT.resolve().parent!=(ROOT/'output').resolve():raise ValueError('Unsafe staging')
    for name in ('flume_a.glb','render-report.json')+tuple(v+'.png' for v in VIEWS):
        p=OUT/name
        if p.is_symlink() or p.resolve().parent!=OUT.resolve():raise ValueError('Unsafe output')
    return claim

def main():
    claim=guard();model=OUT/'flume_a.glb';h=sha(model);script=sha(Path(__file__));claimhash=sha(claim)
    gates={}
    for name,key,value in [('geometry-report.json','passed',True),('resource-report.json','status','pass'),('normal-report.json','pass',True),('determinism.json','passed',True)]:
        p=OUT/name;r=json.loads(p.read_text(encoding='utf8'));assert r[key]==value and r['sha256']==h,name;gates[name]=sha(p)
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(model))
    scene=bpy.context.scene;objects=[o for o in scene.objects if o.type=='MESH'];assert len(objects)==15
    points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    engines=[p.identifier for p in scene.render.bl_rna.properties['engine'].enum_items];assert 'BLENDER_EEVEE' in engines
    scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=32
    scene.render.resolution_x=scene.render.resolution_y=1100;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=0.;scene.view_settings.gamma=1
    scene.world=bpy.data.worlds.new('Neutral flume inspection');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.38,.40,.42,1);bg.inputs['Strength'].default_value=.60
    ao={};props=scene.eevee.bl_rna.properties
    if 'fast_gi_method' in props:
        methods=[p.identifier for p in props['fast_gi_method'].enum_items]
        if 'AMBIENT_OCCLUSION_ONLY' in methods:
            scene.eevee.use_fast_gi=True;scene.eevee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
            scene.eevee.fast_gi_distance=.7;scene.eevee.fast_gi_quality=1
            ao=dict(enabled=True,method=scene.eevee.fast_gi_method,distance_m=scene.eevee.fast_gi_distance,quality=scene.eevee.fast_gi_quality,supported_methods=methods)
    center=Vector((0,0,1.1))
    light_records=[]
    for name,pos,power,size in [('key',(3,-4,6),1100,3),('fill',(-4,-1,4),500,4),('rear',(0,4,6),600,3)]:
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.use_shadow=(name=='key')
        ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
        light_records.append(dict(name=name,position=list(pos),power_w=power,size_m=size,cast_shadow=data.use_shadow))
    data=bpy.data.cameras.new('Dry flume inspection');data.clip_start=.01;data.clip_end=50
    camera=bpy.data.objects.new('Dry flume inspection',data);scene.collection.objects.link(camera);scene.camera=camera
    views=[('whole',(6,-8,5.6),(0,0,1.1),7.,'ORTHO'),('opposite',(-7,4,5.0),(0,0,1.1),7.,'ORTHO'),('top',(1,-2,10),(0,0,1.1),6.6,'ORTHO'),('detail',(5,-6,4),(1.9,0,1.25),2.8,'ORTHO')]
    records={}
    for name,pos,target,scale,projection in views:
        guard();assert sha(model)==h and sha(Path(__file__))==script and sha(claim)==claimhash
        camera.location=pos;target=Vector(target);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();data.type=projection;data.ortho_scale=scale;data.lens=42
        bpy.context.view_layer.update()
        projected=[world_to_camera_view(scene,camera,p) for p in points]
        bounds={'min':[min(p[i] for p in projected) for i in (0,1)],'max':[max(p[i] for p in projected) for i in (0,1)]}
        if name!='detail':assert all(.04<=p.x<=.96 and .04<=p.y<=.96 and p.z>0 for p in projected),(name,bounds)
        path=OUT/(name+'.png');scene.render.filepath=str(path);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        records[name]=dict(resolution=[1100,1100],samples=32,file=path.name,sha256=sha(path),source_sha256=h,camera=list(camera.location),target=list(target),projection=projection,lens_mm=data.lens,ortho_scale=scale,projected_assembly_bounds=bounds,crop_intent='Intentional support and channel wall close-up: outer pier, crosshead, continuous floor, raised wall and open trough. Other stations and long ends cropped. Opaque mating planes remain hidden; actual contact coverage is proven by geometry, not directly visible.' if name=='detail' else 'complete assembly')
    guard();assert sha(model)==h and sha(Path(__file__))==script and sha(claim)==claimhash
    report=dict(status='complete',source_sha256=h,script_sha256=script,claim_sha256=claimhash,images={n:r['sha256'] for n,r in records.items()},view_records=records,resolution=[1100,1100],samples=32,engine=scene.render.engine,imported_meshes=len(objects),qa_report_hashes=gates,lighting=dict(world_strength=.60,exposure=0.,ambient_occlusion=ao,area_lights=light_records),presentation='Exact reimported model with unchanged materials/geometry, neutral world and three area lights. No cutaways, exploded pieces, hidden meshes or extra model geometry. Support and channel detail intentionally crops rest of assembly.',visual_approval='pending aesthetic approval; technical inspection only')
    (OUT/'render-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
