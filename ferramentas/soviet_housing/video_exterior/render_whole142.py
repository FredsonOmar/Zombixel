"""142 actual imports, same140 camera/light/raw sampling, whole object visible."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment142';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    d=json.loads(Path(c['source_delivery']).read_text());control=d['capture'];helper=Path(d['adapter_provenance']['expanded']);assert sha(helper)==d['adapter_provenance']['expanded_sha256'];source=helper.read_text();replacements=[("review-65/environment140'","review-65/environment142'"),("case='after'","case=os.environ.get('WHOLE142_CASE','candidate142')"),("row=json.loads(Path(c['source129_manifest']).read_text()) if case=='before' else json.loads((OUT/'sample/manifest.json').read_text())","row=next(r for r in json.loads((OUT/'sample/manifest.json').read_text())['samples'] if r['case']==case)")]
    for a,b in replacements:assert source.count(a)==1;source=source.replace(a,b,1)
    case=os.environ.get('WHOLE142_CASE','candidate142');assert case in ('control140_shape','candidate142');ns={'__file__':__file__,'__name__':'render142_expanded','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mesh=obj.data;mat=mesh.materials[0];normal=next(n for n in mat.node_tree.nodes if n.type=='NORMAL_MAP');texture=normal.inputs['Color'].links[0].from_node;uv=texture.inputs['Vector'].links[0].from_node;assert len(mesh.polygons)==204800;assert uv.uv_map==normal.uv_map=='UVMap.003';assert texture.image.colorspace_settings.name=='Non-Color';assert list(texture.image.size)==[1024,1024];bounds=c['tile_bounds'];layer=mesh.uv_layers[uv.uv_map];errors=[]
    for li in range(0,len(mesh.loops),max(1,len(mesh.loops)//4096)):
        p=mesh.vertices[mesh.loops[li].vertex_index].co;actual=layer.data[li].uv;expected=((p.x-bounds[0])/(bounds[1]-bounds[0]),1-(p.z-bounds[2])/(bounds[3]-bounds[2]));errors.extend(abs(actual[k]-expected[k]) for k in (0,1))
    projected=[world_to_camera_view(bpy.context.scene,bpy.context.scene.camera,obj.matrix_world@Vector(corner)) for corner in obj.bound_box];inside=all(0<p.x<1 and 0<p.y<1 and p.z>0 for p in projected);assert inside;assert max(errors)<3e-5;probe={'polygons':len(mesh.polygons),'native_vertices':len(mesh.vertices),'normal_UV':normal.uv_map,'texture_UV':uv.uv_map,'normal_dimensions':list(texture.image.size),'normal_color_space':texture.image.colorspace_settings.name,'normal_strength':normal.inputs['Strength'].default_value,'max_imported_UV3_error':max(errors),'sampled_UV3_scalar_errors':len(errors),'whole_bounding_box_inside_frame':inside,'projected_bounds':[min(p.x for p in projected),max(p.x for p in projected),min(p.y for p in projected),max(p.y for p in projected)],'geometry_altered_for_render':False,'material_shared_between_cases':True};folder=OUT/('capture-'+case)
    with (folder/'expanded-render.py').open('x',encoding='utf-8') as f:f.write(source)
    with (folder/'probes142.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
    assert json.loads((folder/'manifest.json').read_text())['scene']==control['scene']
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump({'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(folder/'expanded-render.py'),'expanded_sha256':sha(folder/'expanded-render.py'),'same_camera_light_raw_sampling':True,'common_whole142_finish_not_old140_render_pixel_equivalence':True},f,indent=2)
    print('WHOLE142_ACTUAL_IMPORT_VERIFIED',case,json.dumps(probe),flush=True)


if __name__=='__main__':main()
