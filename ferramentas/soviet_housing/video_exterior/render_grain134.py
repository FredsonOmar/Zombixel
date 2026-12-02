"""134 reimports actual normal-atlas candidate with132's exact presentation.
Read back both normal bindings, UV3 channel samples and actual primitive counts.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment134'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    prior=json.loads(Path(c['source_delivery']).read_text());control=prior['capture'];helper=Path(prior['adapter_provenance']['expanded']);assert sha(helper)==prior['adapter_provenance']['expanded_sha256'];old=helper.read_text();source=old
    changes=[("review-65/environment132'","review-65/environment134'"),
             ("target=Vector(c['presentation']['target'])","target=Vector(control['scene']['target'])"),
             ("camera.location=target+Vector(c['presentation']['camera_offset'])","camera.location=Vector(control['scene']['camera_position'])")]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    back=source
    for a,b in reversed(changes):back=back.replace(b,a,1)
    assert back==old
    ns={'__file__':__file__,'__name__':'grain134_render','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    objects=[obj for obj in bpy.context.scene.objects if obj.type=='MESH'];assert len(objects)==1;obj=objects[0];mesh=obj.data
    names=[m.name for m in mesh.materials];index=names.index('first_window_granules134_plaster');material=mesh.materials[index];normal=next(n for n in material.node_tree.nodes if n.type=='NORMAL_MAP');texture=normal.inputs['Color'].links[0].from_node;image=texture.image;assert image.name.startswith('local134_composed_polarity122_angular_grain');assert image.colorspace_settings.name=='Non-Color';assert list(image.size)==[512,512]
    assert texture.inputs['Vector'].is_linked;uvnode=texture.inputs['Vector'].links[0].from_node;assert uvnode.type=='UVMAP';uvname=uvnode.uv_map;assert normal.uv_map==uvname;uvlayer=mesh.uv_layers[uvname]
    polys=[p for p in mesh.polygons if p.material_index==index];assert len(polys)==51200;coarse=len(mesh.polygons)-len(polys);assert coarse==316800
    maxerror=0.;samples=0
    for poly in polys[::max(1,len(polys)//150)]:
        for loop_index in poly.loop_indices:
            co=mesh.vertices[mesh.loops[loop_index].vertex_index].co;uv=uvlayer.data[loop_index].uv;expected=((co.x-8.502)/.064,1-(co.z-4.702)/.064)
            error=max(abs(uv.x-expected[0]),abs(uv.y-expected[1]));maxerror=max(maxerror,error);samples+=1
    assert maxerror<.00002,('UV3actualimportcoordinates',maxerror)
    oldmaterial=next(m for m in mesh.materials if m.name=='first_window_continuous125_plaster');oldnormal=next(n for n in oldmaterial.node_tree.nodes if n.type=='NORMAL_MAP');assert abs(normal.inputs['Strength'].default_value-1.65)<1e-6;assert normal.inputs['Strength'].default_value==oldnormal.inputs['Strength'].default_value
    folder=OUT/'capture-after';p=folder/'expanded-render.py'
    with p.open('x',encoding='utf-8') as f:f.write(source)
    actual=json.loads((folder/'manifest.json').read_text());assert actual['scene']==control['scene']
    probe={'new_material':material.name,'new_normal_image':image.name,'new_image_dimensions':list(image.size),'color_space':image.colorspace_settings.name,'normal_strength':normal.inputs['Strength'].default_value,'old_normal_strength':oldnormal.inputs['Strength'].default_value,'old_image':oldnormal.inputs['Color'].links[0].from_node.image.name,'fine_polygons':len(polys),'coarse_polygons':coarse,'UV_map_used':'TEXCOORD_3','actual_import_UV_layer':uvname,'normal_node_UV_layer':normal.uv_map,'UV_coordinate_samples':samples,'UV_coordinate_max_error':maxerror,'geometry_changed_for_render':False}
    with (folder/'material-probes134.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
    provenance={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(p),'expanded_sha256':sha(p),'control_render_sha256':control['render_sha256'],'same_camera_light_raw_sampling':True,'material_probe':str(folder/'material-probes134.json'),'material_probe_sha256':sha(folder/'material-probes134.json')}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(provenance,f,indent=2)
    print('GRAIN134_BINDINGS_VERIFIED',json.dumps(probe),flush=True)


if __name__=='__main__':main()
