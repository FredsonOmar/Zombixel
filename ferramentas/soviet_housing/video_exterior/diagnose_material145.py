"""145 diagnostic only: exact low-grain145 GLB, normal shader strength zero.
Not a correction/export/appearance approval; keep original model and normal-map bytes.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment145';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());cfg=json.loads((OUT/'hierarchy-trial145.json').read_text())
    for p,v in {**c['frozen_inputs'],**cfg['sources']}.items():assert sha(p)==v,p
    prior_folder=OUT/'capture-control_lowgrain145';before=json.loads((prior_folder/'manifest.json').read_text());prov=json.loads((prior_folder/'adapter-provenance.json').read_text());helper=Path(prov['expanded']);assert sha(helper)==prov['expanded_sha256'];original=helper.read_text();source=original;changes=[("case=os.environ.get('LAYER145_CASE','candidate145')","case='normaloff_diagnostic145'"),("if r['case']==case)","if r['case']=='control_lowgrain145')"),("scene=bpy.context.scene;scene.render.engine='CYCLES'","normal.inputs['Strength'].default_value=0.;scene=bpy.context.scene;scene.render.engine='CYCLES'")]
    for a,b in changes:assert source.count(a)==1,(a,source.count(a));source=source.replace(a,b,1)
    reverse=source
    for a,b in reversed(changes):assert reverse.count(b)==1;reverse=reverse.replace(b,a,1)
    assert reverse==original;ns={'__file__':__file__,'__name__':'normal_diagnostic145_expanded','control':before};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import bpy
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');normal=next(n for n in obj.data.materials[0].node_tree.nodes if n.type=='NORMAL_MAP');assert normal.inputs['Strength'].default_value==0.;folder=OUT/'capture-normaloff_diagnostic145';after=json.loads((folder/'manifest.json').read_text());assert after['model_sha256']==before['model_sha256'];assert after['scene']==before['scene'];assert sha(after['model'])==before['model_sha256'];assert len(obj.data.polygons)==204800
    with (folder/'expanded-diagnostic.py').open('x',encoding='utf-8') as f:f.write(source)
    with (folder/'diagnostic.json').open('x',encoding='utf-8') as f:json.dump({'question':'Doesnormalmapdominatethevisiblepebblepattern?','original_capture':before,'diagnostic_capture':after,'source_core':str(helper),'source_core_sha256':sha(helper),'expanded':str(folder/'expanded-diagnostic.py'),'expanded_sha256':sha(folder/'expanded-diagnostic.py'),'inverse_edits_recover_source_exact':True,'normal_strength_before':before['normal_strength'],'normal_strength_after':normal.inputs['Strength'].default_value,'polygon_count':len(obj.data.polygons),'only_shader_strength_changed_in_fixture':True,'no_GLB_write':True,'not_fix_or_appearance_approval':True},f,indent=2)
    print('NORMAL145_DIAGNOSTIC_COMPLETE',folder,flush=True)


if __name__=='__main__':main()
