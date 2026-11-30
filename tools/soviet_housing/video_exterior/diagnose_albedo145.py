"""145 shape diagnostic: preserve normal-off fixture, remove albedo texture only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment145';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def neutralize(material):
    shader=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');base=shader.inputs['Base Color']
    for link in list(base.links):material.node_tree.links.remove(link)
    base.default_value=(.4,.4,.4,1)


def main():
    previous=OUT/'capture-normaloff_diagnostic145';d=json.loads((previous/'diagnostic.json').read_text());helper=Path(d['expanded']);assert sha(helper)==d['expanded_sha256'];before=d['diagnostic_capture'];original=helper.read_text();source=original;changes=[("case='normaloff_diagnostic145'","case='neutralcolor_diagnostic145'"),("scene=bpy.context.scene;scene.render.engine='CYCLES'","neutralize(material);scene=bpy.context.scene;scene.render.engine='CYCLES'")]
    for a,b in changes:assert source.count(a)==1;source=source.replace(a,b,1)
    reverse=source
    for a,b in reversed(changes):assert reverse.count(b)==1;reverse=reverse.replace(b,a,1)
    assert reverse==original;ns={'__file__':__file__,'__name__':'neutral_diagnostic145_expanded','control':before,'neutralize':neutralize};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mat=obj.data.materials[0];normal=next(n for n in mat.node_tree.nodes if n.type=='NORMAL_MAP');shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');base=shader.inputs['Base Color'];assert normal.inputs['Strength'].default_value==0. and not base.links;folder=OUT/'capture-neutralcolor_diagnostic145';after=json.loads((folder/'manifest.json').read_text());assert after['scene']==before['scene'];assert after['model_sha256']==before['model_sha256']==sha(after['model']);assert len(obj.data.polygons)==204800
    with (folder/'expanded-diagnostic.py').open('x',encoding='utf-8') as f:f.write(source)
    with (folder/'diagnostic.json').open('x',encoding='utf-8') as f:json.dump({'question':'Doespebblepatternpersistwithoutnormaloralbedotexture?','previous_normaloff_capture':before,'diagnostic_capture':after,'source_core':str(helper),'source_core_sha256':sha(helper),'expanded':str(folder/'expanded-diagnostic.py'),'expanded_sha256':sha(folder/'expanded-diagnostic.py'),'inverse_edits_recover_source_exact':True,'normal_strength':0.,'uniform_linear_color':list(base.default_value),'color_not_brightness_or_photo_matched':True,'roughness_camera_lighting_geometry_unchanged':True,'no_GLB_write':True,'not_fix_or_appearance_approval':True},f,indent=2)
    print('ALBEDO145_DIAGNOSTIC_COMPLETE',folder,flush=True)


if __name__=='__main__':main()
