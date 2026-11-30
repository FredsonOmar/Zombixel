"""137 actual glTF import, exact134expanded renderer/camera/lights, unchanged materials."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment137';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'face-trial137.json').read_text()));c['frozen_inputs'].update(c['sources'])
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    d=json.loads(Path(c['source_delivery']).read_text());control=d['capture'];helper=Path(d['adapter_provenance']['expanded']);assert sha(helper)==d['adapter_provenance']['expanded_sha256'];original=helper.read_text();a="review-65/environment134'";b="review-65/environment137'";assert original.count(a)==1;source=original.replace(a,b,1);assert source.replace(b,a,1)==original;anchor="c=json.loads((OUT/'claim.json').read_text());row=";replacement="c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'face-trial137.json').read_text()));c['frozen_inputs'].update(c['sources']);row=";assert source.count(anchor)==1;source=source.replace(anchor,replacement,1);assert source.replace(replacement,anchor,1).replace(b,a,1)==original;ns={'__file__':__file__,'__name__':'faces137_expanded','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    obj=next(x for x in bpy.context.scene.objects if x.type=='MESH');mesh=obj.data;fine=next(m for m in mesh.materials if m.name=='first_window_granules134_plaster');normal=next(n for n in fine.node_tree.nodes if n.type=='NORMAL_MAP');texture=normal.inputs['Color'].links[0].from_node;uv=texture.inputs['Vector'].links[0].from_node;index=list(mesh.materials).index(fine);polys=[p for p in mesh.polygons if p.material_index==index];assert len(polys)==51200;assert len(mesh.polygons)==368000
    probe={'fine_polygons':len(polys),'coarse_polygons':len(mesh.polygons)-len(polys),'fine_image':texture.image.name,'fine_UV':uv.uv_map,'normal_UV':normal.uv_map,'fine_strength':normal.inputs['Strength'].default_value,'texture_dimensions':list(texture.image.size),'color_space':texture.image.colorspace_settings.name,'geometry_altered_for_render':False}
    assert uv.uv_map==normal.uv_map;assert texture.image.colorspace_settings.name=='Non-Color';folder=OUT/'capture-after';expanded=folder/'expanded-render.py'
    with expanded.open('x',encoding='utf-8') as f:f.write(source)
    with (folder/'probes137.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
    capture=json.loads((folder/'manifest.json').read_text());assert capture['scene']==control['scene'];provenance={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(expanded),'expanded_sha256':sha(expanded),'same_camera_light_raw_sampling':True,'source_render_sha256':control['render_sha256']}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(provenance,f,indent=2)
    print('RIMS137_ACTUAL_IMPORT_VERIFIED',json.dumps(probe),flush=True)


if __name__=='__main__':main()
