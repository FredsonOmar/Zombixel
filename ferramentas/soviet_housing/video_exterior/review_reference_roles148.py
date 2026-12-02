"""Reference-scope correction: render unchanged148 in preserved144 camera."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment148/reference-role-correction';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert c['model_geometry_generation_authorized_in_this_step'] is False
    for p,v in c['inputs'].items():assert sha(p)==v,p
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];control=json.loads(Path(c['baseline_capture']).read_text());helper=Path(c['capture_core']);source=helper.read_text();a="folder=OUT/('capture-'+case)";b="folder=OUT/'reference-role-correction/capture-front148'";assert source.count(a)==1;source=source.replace(a,b,1)
    ns={'__file__':__file__,'__name__':'reference_review148_expanded','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mesh=obj.data;normal=next(n for n in mesh.materials[0].node_tree.nodes if n.type=='NORMAL_MAP');tex=normal.inputs['Color'].links[0].from_node;uv=tex.inputs['Vector'].links[0].from_node;assert len(mesh.polygons)==204800;assert uv.uv_map==normal.uv_map=='UVMap.003';assert tex.image.colorspace_settings.name=='Non-Color';assert list(tex.image.size)==[1024,1024];assert abs(normal.inputs['Strength'].default_value-1.65)<1e-6
    projected=[world_to_camera_view(bpy.context.scene,bpy.context.scene.camera,obj.matrix_world@Vector(corner)) for corner in obj.bound_box];assert all(0<p.x<1 and 0<p.y<1 and p.z>0 for p in projected);folder=OUT/'capture-front148';manifest=json.loads((folder/'manifest.json').read_text());assert manifest['scene']==control['scene'];assert manifest['model_sha256']==c['candidate_sha256']==sha(c['candidate_model']);assert sha(manifest['render'])==manifest['render_sha256']
    with (folder/'expanded-render.py').open('x',encoding='utf-8') as f:f.write(source)
    probe={'primary_reference_unchanged':True,'new_geometry_generated':False,'model_sha256':c['candidate_sha256'],'scene_exactly_matches_preserved144':True,'normal_UV':normal.uv_map,'normal_dimensions':list(tex.image.size),'normal_color_space':tex.image.colorspace_settings.name,'normal_strength':normal.inputs['Strength'].default_value,'polygons':len(mesh.polygons),'whole_bbox_inside_frame':True,'source_helper_sha256':sha(helper),'expanded_sha256':sha(folder/'expanded-render.py'),'capture_adapter_sha256':sha(__file__)}
    with (folder/'probes.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
    for p,v in c['inputs'].items():assert sha(p)==v,p
    print('REFERENCE_ROLE_REVIEW148_NATIVE_VERIFIED',json.dumps(probe),flush=True)


if __name__=='__main__':main()
