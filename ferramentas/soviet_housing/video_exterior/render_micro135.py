"""135 real reimported microgeometry, frozen132 camera/light and base normal.
Do not apply134normalatlas a second time. Actualmeshcounts read back after render.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment135'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    prior=json.loads(Path(c['source132_delivery']).read_text());control=prior['capture'];helper=Path(prior['adapter_provenance']['expanded']);assert sha(helper)==prior['adapter_provenance']['expanded_sha256'];old=helper.read_text();source=old
    changes=[("review-65/environment132'","review-65/environment135'"),
             ("assert sha(c['source_model'])==c['frozen_inputs'][c['source_model']]","assert sha(c['source132_model'])==c['frozen_inputs'][c['source132_model']]"),
             ("target=Vector(c['presentation']['target'])","target=Vector(control['scene']['target'])"),
             ("camera.location=target+Vector(c['presentation']['camera_offset'])","camera.location=Vector(control['scene']['camera_position'])")]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    back=source
    for a,b in reversed(changes):back=back.replace(b,a,1)
    assert back==old
    ns={'__file__':__file__,'__name__':'micro135_render','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mesh=obj.data;assert len(mesh.materials)==1 and len(mesh.polygons)==777600;mat=mesh.materials[0];node=next(n for n in mat.node_tree.nodes if n.type=='NORMAL_MAP');image=node.inputs['Color'].links[0].from_node.image;assert image.name=='first_window_polarity122_authored_normal';assert abs(node.inputs['Strength'].default_value-1.65)<1e-6
    folder=OUT/'capture-after';path=folder/'expanded-render.py'
    with path.open('x',encoding='utf-8') as f:f.write(source)
    actual=json.loads((folder/'manifest.json').read_text());assert actual['scene']==control['scene'];probe={'actual_imported_polygons':len(mesh.polygons),'material_count':len(mesh.materials),'material_name':mat.name,'normal_image':image.name,'normal_strength':node.inputs['Strength'].default_value,'normal_color_space':image.colorspace_settings.name,'UV_layers':[x.name for x in mesh.uv_layers],'uses134composednormal':False,'purpose':'Microgeometrycoupled to134heightbut132base-material;notduplicatingfine-normalmap.'}
    with (folder/'geometry-probe135.json').open('x',encoding='utf-8') as f:json.dump(probe,f,indent=2)
    provenance={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(path),'expanded_sha256':sha(path),'control_render_sha256':control['render_sha256'],'same_camera_light_raw_sampling_as132134':True,'geometry_probe':str(folder/'geometry-probe135.json'),'geometry_probe_sha256':sha(folder/'geometry-probe135.json')}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(provenance,f,indent=2)
    print('MICRO135_ACTUAL_IMPORT_VERIFIED',json.dumps(probe),flush=True)


if __name__=='__main__':main()
