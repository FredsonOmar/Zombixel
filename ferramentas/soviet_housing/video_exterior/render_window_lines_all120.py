"""Same-camera before/after captures for bulk inherited window-jamb cleanup."""
from pathlib import Path
import array,hashlib,json,math,os
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65/window-lines-all120';CASE=os.environ.get('ALLWINDOW_CASE','after');assert CASE in ('before','after');OUT=BASE/CASE;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
VIEWS=('frente_comum','frente_desnivelada','traseira','fachada')


def preflight():
    claim=json.loads((BASE/'render-claim.json').read_text());
    if CASE=='before':claim['model']=claim['before_model'];claim['model_sha256']=claim['before_model_sha256'];claim['model_document_inventory']['triangles']=claim['before_triangles']
    assert claim['owner']=='soviet-housing-conversation-video-exterior';selected=[v for v in os.environ.get('ALLWINDOW_VIEWS',','.join(VIEWS)).split(',') if v]
    if not selected or len(selected)!=len(set(selected)) or any(v not in VIEWS for v in selected):raise RuntimeError('Invalid whole120view selection')
    for view in selected:
        if (OUT/('capture-'+view)).exists():raise RuntimeError('Fresh whole120capture required: '+view)
    for path,expected in [(claim['model'],claim['model_sha256']),(claim['active_choice'],claim['active_choice_sha256']),(claim['refinement_stop_record'],claim['refinement_stop_record_sha256']),(claim['selection_registry'],claim['selection_registry_sha256']),('C:/Projects/regression-automation/state/STOP',claim['central_STOP_sha256'])]:assert sha(path)==expected,path
    return claim,selected


def main():
    claim,selected=preflight()
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=claim['model']);bpy.context.view_layer.update();objects=[obj for obj in bpy.context.scene.objects if obj.type=='MESH'];assert len(objects)==claim['model_document_inventory']['meshes'];assert sum(len(obj.data.polygons) for obj in objects)==claim['model_document_inventory']['triangles']
    def signature():
        result={}
        for obj in objects:
            h=hashlib.sha256();coords=array.array('f',[0.])*(len(obj.data.vertices)*3);obj.data.vertices.foreach_get('co',coords);h.update(coords.tobytes());indices=array.array('i',[0])*len(obj.data.loops);obj.data.loops.foreach_get('vertex_index',indices);h.update(indices.tobytes());material_ids=array.array('i',[0])*len(obj.data.polygons);obj.data.polygons.foreach_get('material_index',material_ids);h.update(material_ids.tobytes());h.update(json.dumps({'matrix':[list(row) for row in obj.matrix_world],'slots':[slot.material.name if slot.material else None for slot in obj.material_slots]},sort_keys=True).encode());result[obj.name]=h.hexdigest()
        return result
    original_signature=signature()
    def points_for(group):return [obj.matrix_world@Vector(p) for obj in group for p in obj.bound_box]
    allpoints=points_for(objects);lo=Vector(tuple(min(p[i] for p in allpoints) for i in range(3)));hi=Vector(tuple(max(p[i] for p in allpoints) for i in range(3)));center=(lo+hi)*.5;width,depth,height=hi-lo
    def matches(prefixes):return [o for o in objects if any(o.name.startswith(prefix) for prefix in prefixes)]
    roof=matches(('weathered_roof_metal','roof_membrane','roof_service_','roof_dark_openings','roof_dish_shell'))
    entry=matches(('primary_entrance_brown_leaf','primary_left_mirrored_door','primary_right_leaf_inset','primary_door_Uframe','primary_panel','primary_lamp81','primary_canopy_top_finish','primary_headwall_bluegreen','first_window101','first_window_sill'))
    balconies=matches(('reference_balcony_blue_panels','reference_balcony_white_cladding','primary_low_balcony_brown_pale_paint','uppermost_balcony_dark_slab'))
    assert roof and entry and balconies
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.35;scene.world.use_nodes=True;nodes=scene.world.node_tree.nodes;bg=nodes.get('Background');sky=nodes.new('ShaderNodeTexSky');types={x.identifier for x in sky.bl_rna.properties['sky_type'].enum_items};sky.sky_type='NISHITA' if 'NISHITA' in types else 'MULTIPLE_SCATTERING';sky.sun_elevation=math.radians(33);sky.sun_rotation=math.radians(125);sky.sun_disc=False;bw=nodes.new('ShaderNodeRGBToBW');scene.world.node_tree.links.new(sky.outputs['Color'],bw.inputs[0]);scene.world.node_tree.links.new(bw.outputs[0],bg.inputs['Color']);bg.inputs['Strength'].default_value=.25
    light=bpy.data.lights.new('Whole120_review_daylight','SUN');light.energy=1.;light.angle=.20;sun=bpy.data.objects.new(light.name,light);scene.collection.objects.link(sun);sun.location=center+Vector((-width*.4,-width*.6,width));sun.rotation_euler=(center-sun.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=max(width,depth)*8,location=(center.x,center.y,lo.z-.03));ground=bpy.context.object;ground.name='Whole120_review_ground_not_model';mat=bpy.data.materials.new('Whole120_review_ground');mat.use_nodes=True;shader=mat.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=(.13,.125,.11,1);shader.inputs['Roughness'].default_value=.96;ground.data.materials.append(mat)
    camdata=bpy.data.cameras.new('Whole120_review_camera');camera=bpy.data.objects.new(camdata.name,camdata);scene.collection.objects.link(camera);scene.camera=camera;camdata.type='ORTHO';camdata.lens=52;camdata.clip_start=.05;camdata.clip_end=1000
    materials={slot.material for obj in objects for slot in obj.material_slots if slot.material};plaster=next(m for m in materials if m.name.startswith('first_window_environment103_fine_stucco'));normal=next(n for n in plaster.node_tree.nodes if n.type=='NORMAL_MAP');image=normal.inputs['Color'].links[0].from_node.image;assert abs(normal.inputs['Strength'].default_value-1.65)<1e-6;assert image.colorspace_settings.name=='Non-Color';material_probe={'material':plaster.name,'normal_strength':normal.inputs['Strength'].default_value,'normal_image':image.name,'normal_dimensions':list(image.size),'normal_color_space':image.colorspace_settings.name,'scope':'Existing firstwindowpanel only; no global facade reassignment'}
    viewdefs={'frente_comum':((-4.5,-4.5,4.6),(0,-1,0),(1280,1100),4.6),'frente_desnivelada':((4.7,-4.5,3.4),(0,-1,0),(1280,1100),4.6),'traseira':((-4.5,4.5,4.6),(0,1,0),(1280,1100),4.6),'fachada':((0,-4.5,7.3),(0,-1,0),(1800,650),58.)}
    for view in selected:
        target,direction,size,scale=viewdefs[view];target=Vector(target);direction=Vector(direction).normalized();group=objects;points=[target+Vector((x,0,z)) for x in (-scale*.40,scale*.40) for z in (-scale*size[1]/size[0]*.40,scale*size[1]/size[0]*.40)];camdata.ortho_scale=scale;scene.render.resolution_x,scene.render.resolution_y=size;distance=10.
        for attempt in range(60):
            camera.location=target+direction*distance;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();projected=[world_to_camera_view(scene,camera,p) for p in points]
            if all(.045<=p.x<=.955 and .045<=p.y<=.955 and p.z>camdata.clip_start for p in projected):break
            distance*=1.08
        else:raise RuntimeError('Cannot frame whole120view '+view)
        folder=OUT/('capture-'+view);folder.mkdir(parents=True);path=folder/(view+'.png');assert not path.exists();scene.render.filepath=str(path);result=bpy.ops.render.render(write_still=True);assert result=={'FINISHED'} and path.is_file();assert signature()==original_signature;assert sha(claim['model'])==claim['model_sha256'];frame={'all_target_bounds_inside':True,'margin':.045,'projected_min':[min(p[i] for p in projected) for i in range(3)],'projected_max':[max(p[i] for p in projected) for i in range(3)],'target_object_count':len(group),'target_objects':[o.name for o in group],'whole_building_in_frame':view=='geral','other_views_intentional_component_closeups':view!='geral'}
        record={'view':view,'model':claim['model'],'model_sha256':claim['model_sha256'],'render':str(path),'render_sha256':sha(path),'adapter_sha256':sha(__file__),'claim_sha256':sha(BASE/'render-claim.json'),'camera_position':list(camera.location),'camera_rotation':list(camera.rotation_euler),'target':list(target),'lens':camdata.lens,'resolution':list(size),'frame':frame,'scene':{'engine':scene.render.engine,'samples':scene.cycles.samples,'denoise':scene.cycles.use_denoising,'world_strength':bg.inputs['Strength'].default_value,'sun_energy':light.energy,'sun_angle':light.angle,'sun_rotation':list(sun.rotation_euler),'exposure':scene.view_settings.exposure,'view_transform':scene.view_settings.view_transform},'imported_meshes':len(objects),'imported_triangles':sum(len(o.data.polygons) for o in objects),'model_bounds':{'min':list(lo),'max':list(hi)},'original_native_signatures':original_signature,'native_model_geometry_and_material_assignment_unchanged':True,'material_probe':material_probe,'no_new_model_export':True,'engine_integration':False,'human_visual_approval':False}
        with (folder/'manifest.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
        print('WHOLE120_VIEW_READY',view,str(path),flush=True)
    assert sha(claim['active_choice'])==claim['active_choice_sha256'];assert sha(claim['refinement_stop_record'])==claim['refinement_stop_record_sha256'];print('WHOLE120_PRESENTATION_COMPLETE',','.join(selected),flush=True)


if __name__=='__main__':main()
