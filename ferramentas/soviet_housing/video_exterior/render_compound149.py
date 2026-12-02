"""149 matched-pair imports in unchanged144 camera/light; primary134 target."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment149';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    prior=json.loads(Path(c['source_delivery']).read_text());control=prior['capture'];helper=Path(c['capture_core']);assert sha(helper)==prior['adapter_provenance']['expanded_sha256'];source=helper.read_text();replacements=[("review-65/environment144'","review-65/environment149'"),("case='after'","case=os.environ.get('COMPOUND149_CASE','candidate149')"),("row=json.loads((OUT/'sample/manifest.json').read_text())","row=next(r for r in json.loads((OUT/'sample/manifest.json').read_text())['samples'] if r['case']==case)")]
    for a,b in replacements:assert source.count(a)==1;source=source.replace(a,b,1)
    case=os.environ.get('COMPOUND149_CASE','candidate149');assert case in ('control_lowgrain149','candidate149');ns={'__file__':__file__,'__name__':'render149_expanded','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mesh=obj.data;normal=next(n for n in mesh.materials[0].node_tree.nodes if n.type=='NORMAL_MAP');tex=normal.inputs['Color'].links[0].from_node;uv=tex.inputs['Vector'].links[0].from_node;assert len(mesh.polygons)==204800;assert uv.uv_map==normal.uv_map=='UVMap.003';assert tex.image.colorspace_settings.name=='Non-Color';assert list(tex.image.size)==[1024,1024];bounds=c['tile_bounds'];layer=mesh.uv_layers[uv.uv_map];errors=[]
    for li in range(0,len(mesh.loops),max(1,len(mesh.loops)//4096)):
        p=mesh.vertices[mesh.loops[li].vertex_index].co;actual=layer.data[li].uv;expected=((p.x-bounds[0])/(bounds[1]-bounds[0]),1-(p.z-bounds[2])/(bounds[3]-bounds[2]));errors.extend(abs(actual[k]-expected[k]) for k in (0,1))
    points=[world_to_camera_view(bpy.context.scene,bpy.context.scene.camera,obj.matrix_world@Vector(corner)) for corner in obj.bound_box];inside=all(0<p.x<1 and 0<p.y<1 and p.z>0 for p in points);assert inside and max(errors)<3e-5;folder=OUT/('capture-'+case);probe={'polygons':len(mesh.polygons),'normal_UV':normal.uv_map,'texture_UV':uv.uv_map,'normal_dimensions':list(tex.image.size),'normal_color_space':tex.image.colorspace_settings.name,'normal_strength':normal.inputs['Strength'].default_value,'normal_image':tex.image.name,'max_imported_UV3_error':max(errors),'whole_bounding_box_inside_frame':inside,'geometry_altered_for_render':False}
    with (folder/'expanded-render.py').open('x',encoding='utf-8') as f:f.write(source)
    with (folder/'probes149.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
    assert json.loads((folder/'manifest.json').read_text())['scene']==control['scene']
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump({'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(folder/'expanded-render.py'),'expanded_sha256':sha(folder/'expanded-render.py'),'same144_camera_light_and_raw_sampling':True},f,indent=2)
    print('COMPOUND149_ACTUAL_IMPORT_VERIFIED',json.dumps(probe),flush=True)


if __name__=='__main__':main()
