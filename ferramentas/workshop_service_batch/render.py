"""Render one audited final batch GLB per invocation in Mixar/Cycles."""
from pathlib import Path
import argparse,hashlib,json,math,sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/workshop-service-batch'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('design');p.add_argument('--views',nargs='+',choices=['hero','reverse','detail']);p.add_argument('--revision',default='');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    if manifest['owner']!=claim['owner'] or claim['owner']!='workshop-shed-approved-follow-on-continuous-service':raise ValueError('Owner changed')
    item=next(i for i in manifest['items'] if i['id']==args.design)
    model=ROOT/'assets/environment_3d/workshop_service_batch'/(item['stem']+'.glb')
    audit=json.loads((OUT/'audit'/(item['id']+'.json')).read_text(encoding='utf-8'))
    if not audit['passed'] or audit['sha256']!=sha(model):raise RuntimeError('Unaudited model')
    if args.revision and (not args.revision.replace('-','').isalnum()):raise ValueError('Invalid render revision')
    folder=OUT/'renders'/(item['id']+('-'+args.revision if args.revision else ''))
    if folder.exists():raise FileExistsError('Preserve previous render directory')
    folder.mkdir(parents=True,exist_ok=False)
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model));bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if len(meshes)!=audit['counts']['meshes']:raise RuntimeError('Reimport count differs')
    pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector([min(p[k] for p in pts) for k in range(3)]);hi=Vector([max(p[k] for p in pts) for k in range(3)]);center=(lo+hi)/2;size=max(hi-lo)
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.render.resolution_x=1200;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=0
    scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.7,.75,.8,1);bg.inputs['Strength'].default_value=.55
    for name,offset,energy in [('Key',(1.5,-2,2.8),70),('Fill',(-2,-.7,1.5),35),('Rim',(.4,2,2),45)]:
        d=bpy.data.lights.new(name,'AREA');d.energy=energy*size*size;d.shape='DISK';d.size=size*2
        obj=bpy.data.objects.new(name,d);scene.collection.objects.link(obj);obj.location=center+Vector(offset)*size;obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=size*12,location=(center.x,center.y,lo.z-.002))
    ground=bpy.context.object;ground.name='inspection_ground_NOT_IN_MODEL';mat=bpy.data.materials.new('inspection_ground');mat.diffuse_color=(.32,.33,.34,1);mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.32,.33,.34,1);bs.inputs['Roughness'].default_value=.95;ground.data.materials.append(mat)
    data=bpy.data.cameras.new('Inspection');data.type='ORTHO';cam=bpy.data.objects.new('Inspection',data);scene.collection.objects.link(cam);scene.camera=cam
    directions=[('hero',(1,-1,.75)),('reverse',(-1,1,.65)),('detail',(1,-1,.9))]
    records=[]
    if args.views:
        prior=json.loads((OUT/'renders'/item['id']/'render-manifest.json').read_text(encoding='utf-8'))
        if prior['model_sha256']!=audit['sha256']:raise RuntimeError('Cannot merge renders from another model revision')
        records=[image for image in prior['images'] if image['view'] not in args.views]
    for view,direction in directions:
        if args.views and view not in args.views:continue
        target=center.copy();viewpts=pts;detail_scale=None
        if view=='detail':
            if args.design=='workshop_tool_trolley':
                selected=[o for o in meshes if '_1_1' in o.name]
            elif args.design=='workshop_parts_washer':
                selected=[o for o in meshes if o.name.startswith('Cuba') or o.name.startswith('Tubo') or o.name.startswith('Bico')];direction=(.5,-1,1.65)
            else:
                selected=[o for o in meshes if o.name in ('Berco_inferior_1','Sapata_1')];direction=(1,-1,.4)
            if not selected:raise ValueError('Missing detail subject')
            viewpts=[o.matrix_world@Vector(c) for o in selected for c in o.bound_box]
            target=Vector([(min(p[k] for p in viewpts)+max(p[k] for p in viewpts))/2 for k in range(3)])
        cam.location=target+Vector(direction).normalized()*size*5;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        inv=cam.rotation_euler.to_quaternion().inverted();projected=[inv@(p-target) for p in viewpts]
        data.ortho_scale=max(2*max(abs(p.x) for p in projected),2*(1200/900)*max(abs(p.y) for p in projected))*1.18
        data.clip_start=.001;data.clip_end=size*30
        path=folder/(view+'.png');scene.render.filepath=str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True) or not path.exists():raise RuntimeError('Render failed')
        records.append({'view':view,'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'target':list(target),'camera':list(cam.location),'ortho_scale':data.ortho_scale})
    if sha(model)!=audit['sha256']:raise RuntimeError('Model changed during render')
    record={'id':item['id'],'label':item['label'],'model':model.relative_to(ROOT).as_posix(),'model_sha256':sha(model),'renderer':'Mixar/Cycles','script_sha256':sha(Path(__file__)),'images':records,'visual_inspection':'pending parent pixel review'}
    (folder/'render-manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print('BATCH_RENDER',json.dumps(record,ensure_ascii=False))


if __name__=='__main__':main()
