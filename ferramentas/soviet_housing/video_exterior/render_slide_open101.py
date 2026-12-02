"""Render existing open pose outside + isolated reverse inspection, no room."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,math,os
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101/open-inspection'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
pause=json.loads((OUT/'coordination-pause-eave-back-bevel-followup.json').read_text())
release=OUT/'coordination-release-eave-back-bevel-followup.json'
released=release.exists() and json.loads(release.read_text()).get('status')=='releasedearlybyrequester'
assert datetime.now(timezone.utc)>=datetime.fromisoformat(pause['until_utc']) or released,'Native authoring launch paused until fixed deadline'
assert sha(claim['source']['path'])==claim['source']['sha256']
model=OUT/'candidate/bloco_baixo_video_envelhecido_janela_aberta.glb';model_hash=sha(model)
folder=OUT/('captures'+os.environ.get('SLIDE_OPEN101_CAPTURE_SUFFIX',''));assert folder.parent==OUT and not folder.exists();folder.mkdir()
views=os.environ.get('SLIDE_OPEN101_VIEWS','outside,inside').split(',');assert set(views)<=set(('outside','inside','outside_isolated'))
records=[]
for view in views:
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model));meshes=[ob for ob in bpy.context.scene.objects if ob.type=='MESH'];assert meshes
    bpy.context.view_layer.update();kept=[]
    if view in ('inside','outside_isolated'):
        # All visibility changes are presentation-only, never saved to the GLB.
        for ob in meshes:
            eligible=ob.name.startswith(('first_window101_','first_window_sill100','primary_window_white_frames')) or any(slot.material and slot.material.name.startswith(('first_window98_left_glazing','first_window98_right_glazing')) for slot in ob.material_slots)
            if not eligible:ob.hide_render=True;continue
            bm=bmesh.new();bm.from_mesh(ob.data);remove=[]
            for face in bm.faces:
                pts=[ob.matrix_world@v.co for v in face.verts]
                if not all(6.84<=p.x<=8.16 and -4.48<=p.y<=-4.12 and 4.0<=p.z<=5.42 for p in pts):remove.append(face)
            bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(ob.data);bm.free()
            if not ob.data.polygons:ob.hide_render=True
            else:kept.append({'object':ob.name,'triangles':sum(len(p.vertices)-2 for p in ob.data.polygons)})
        assert sum(x['triangles'] for x in kept)==444,kept
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.world.use_nodes=True;world=scene.world.node_tree;bg=world.nodes.get('Background');sky=world.nodes.new('ShaderNodeTexSky')
    types={x.identifier for x in sky.bl_rna.properties['sky_type'].enum_items};sky.sky_type='NISHITA' if 'NISHITA' in types else 'MULTIPLE_SCATTERING';sky.sun_elevation=math.radians(33);sky.sun_rotation=math.radians(125);sky.sun_disc=False;world.links.new(sky.outputs['Color'],bg.inputs['Color']);bg.inputs['Strength'].default_value=.25
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.35
    def aim(ob,p):ob.rotation_euler=(Vector(p)-ob.location).to_track_quat('-Z','Y').to_euler()
    light=bpy.data.lights.new('InspectionDaylight','SUN');light.energy=1.;light.angle=.20;sun=bpy.data.objects.new('InspectionDaylight',light);scene.collection.objects.link(sun);sun.location=(-25,-48,72);aim(sun,(0,0,8))
    if view=='outside':position=(6.30,-7.15,5.12);target=(7.50,-4.22,4.725);lens=58
    elif view=='outside_isolated':position=(6.60,-7.05,5.08);target=(7.50,-4.21,4.725);lens=52
    else:position=(8.28,-1.22,5.13);target=(7.50,-4.19,4.725);lens=58
    cam_data=bpy.data.cameras.new('WindowInspection');cam=bpy.data.objects.new('WindowInspection',cam_data);scene.collection.objects.link(cam);scene.camera=cam;cam.location=Vector(position);cam_data.type='PERSP';cam_data.lens=lens;cam_data.clip_start=.03;cam_data.clip_end=500;aim(cam,target)
    if view!='outside':
        fill=bpy.data.lights.new('IsolatedInspectionFill','AREA');fill.energy=65;fill.shape='DISK';fill.size=2.0;lamp=bpy.data.objects.new('IsolatedInspectionFill',fill);scene.collection.objects.link(lamp);lamp.location=Vector(position)+Vector((-1,0,.5));aim(lamp,target)
    path=folder/(view+'.png');assert not path.exists();scene.render.filepath=str(path);result=bpy.ops.render.render(write_still=True);assert 'FINISHED' in result and path.exists()
    records.append({'view':view,'path':str(path),'sha256':sha(path),'camera':position,'target':target,'lens':lens,'isolated':view!='outside','kept':kept,'purpose':'Fullactualbuildingwithbackingandcurtainsretained' if view=='outside' else 'Actualwindowgeometryisolated; surroundingwall/opaqueplaceholderbacking/curtainshiddenonlyinrender; noauthoredinterior','inspection_fill':view!='outside'});print('OPEN101_RENDER_OK',view,flush=True)
assert sha(model)==model_hash and sha(claim['source']['path'])==claim['source']['sha256']
(folder/'manifest.json').write_text(json.dumps({'model':str(model),'model_sha256':model_hash,'adapter':str(Path(__file__)),'adapter_sha256':sha(__file__),'renders':records,'appearance_approved':False,'no_room_authored':True},indent=2),encoding='utf-8')
