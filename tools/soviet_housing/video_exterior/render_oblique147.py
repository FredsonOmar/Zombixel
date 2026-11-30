"""147 camera-only diagnostic: matched oblique pair, same files and lighting."""
from pathlib import Path
import copy,hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment147';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=OUT/'capture-after/expanded-render.py';control=copy.deepcopy(json.loads(Path(c['source_delivery']).read_text())['capture']);original_scene=copy.deepcopy(control['scene']);target=control['scene']['target'];control['scene']['camera_position']=[target[0]-.23,target[1]-.16,target[2]+.03]
    source=helper.read_text();replacements=[("case='after'","case=os.environ['OBLIQUE147_CASE']"),("row=json.loads((OUT/'sample/manifest.json').read_text())","row=({'path':c['source_model'],'sha256':c['frozen_inputs'][c['source_model']]} if case=='oblique-control146' else json.loads((OUT/'sample/manifest.json').read_text()))")]
    for a,b in replacements:assert source.count(a)==1;source=source.replace(a,b,1)
    rows=[]
    for case in ('oblique-control146','oblique-candidate147'):
        os.environ['OBLIQUE147_CASE']=case
        ns={'__file__':__file__,'__name__':'render147_oblique_expanded','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
        obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');normal=next(n for n in obj.data.materials[0].node_tree.nodes if n.type=='NORMAL_MAP');texture=normal.inputs['Color'].links[0].from_node;uv=texture.inputs['Vector'].links[0].from_node
        projected=[world_to_camera_view(bpy.context.scene,bpy.context.scene.camera,obj.matrix_world@Vector(corner)) for corner in obj.bound_box];inside=all(0<p.x<1 and 0<p.y<1 and p.z>0 for p in projected);assert inside;assert normal.uv_map==uv.uv_map=='UVMap.003';assert texture.image.colorspace_settings.name=='Non-Color';assert list(texture.image.size)==[1024,1024];assert abs(normal.inputs['Strength'].default_value-1.65)<1e-6
        folder=OUT/('capture-'+case);manifest=json.loads((folder/'manifest.json').read_text());assert sha(manifest['model'])==manifest['model_sha256'];assert sha(manifest['render'])==manifest['render_sha256'];normalized=copy.deepcopy(manifest['scene'])
        for key in ('camera_position','camera_rotation'):normalized[key]=original_scene[key]
        assert normalized==original_scene
        probe={'case':case,'model':manifest['model'],'model_sha256':manifest['model_sha256'],'render':manifest['render'],'render_sha256':manifest['render_sha256'],'manifest':str(folder/'manifest.json'),'manifest_sha256':sha(folder/'manifest.json'),'whole_bounding_box_inside_frame':inside,'normal_UV':normal.uv_map,'normal_dimensions':list(texture.image.size),'normal_color_space':texture.image.colorspace_settings.name,'normal_strength':normal.inputs['Strength'].default_value,'polygons':len(obj.data.polygons),'only_camera_changed_from_front_presentation':True,'geometry_or_material_modified_for_presentation':False}
        with (folder/'probes147-oblique.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
        rows.append(probe)
    assert json.loads(Path(rows[0]['manifest']).read_text())['scene']==json.loads(Path(rows[1]['manifest']).read_text())['scene']
    with (OUT/'expanded-oblique-render147.py').open('x',encoding='utf-8') as f:f.write(source)
    with (OUT/'oblique-pair147.json').open('x',encoding='utf-8') as f:json.dump({'rows':rows,'adapter':__file__,'adapter_sha256':sha(__file__),'original_helper':str(helper),'original_helper_sha256':sha(helper),'expanded_sha256':sha(OUT/'expanded-oblique-render147.py'),'reference_camera_or_physical_depth_not_calibrated':True,'camera_only_diagnostic_not_geometry_gain':True},f,indent=2)
    print('OBLIQUE147_MATCHED_PAIR_VERIFIED',flush=True)


if __name__=='__main__':main()
