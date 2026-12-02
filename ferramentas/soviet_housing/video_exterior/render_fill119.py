"""119 unchanged118GLB, ambient-fill diagnostic only; no material/asset edits."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment119';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
OLD="    background.inputs['Strength'].default_value = .25"
NEW="    background.inputs['Strength'].default_value = .08"


def prepare(view):
    assert view in ('grain','general');c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for k in ('source_delivery','accepted_sill','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    for row in c['source_models']:assert sha(row['path'])==row['sha256']
    for row in json.loads(Path(c['accepted_sill']).read_text())['models_preserved']:assert sha(row['path'])==row['sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];folder=OUT/('capture-'+view);assert not folder.exists();control=OUT.parent/'environment118'/('capture-'+view)/'after/manifest.json';cm=json.loads(control.read_text());sourcepath=Path(cm['expanded_core']);assert sha(sourcepath)==cm['expanded_core_sha256'];source=sourcepath.read_text();assert source.count(OLD)==1;oldout='OUT = Path(%r)'%str(sourcepath.parent);newout='OUT = Path(%r)'%str(folder);assert source.count(oldout)==1;source=source.replace(oldout,newout,1).replace(OLD,NEW,1);assert source.replace(newout,oldout,1).replace(NEW,OLD,1)==sourcepath.read_text();assert cm['record']['model_sha256']==next(r['sha256'] for r in c['source_models'] if r['case']=='closed');return c,folder,control,cm,source


def main():
    view=os.environ.get('FILL119_VIEW','grain');c,folder,control,cm,source=prepare(view);CORE=ROOT/'ferramentas/soviet_housing/render.py';ns={'__file__':str(CORE),'__name__':'ambient_fill119'};exec(compile(source,str(CORE),'exec'),ns);row=ns['render_variant']('video_envelhecido');assert row['model_sha256']==cm['record']['model_sha256'];bpy=ns['bpy'];scene=bpy.context.scene;bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');sun=[o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN'];assert len(sun)==1;sun=sun[0];assert abs(bg.inputs['Strength'].default_value-.08)<1e-7 and abs(sun.data.energy-1)<1e-7 and abs(sun.data.angle-.20)<1e-7 and list(sun.data.color)==[1,1,1];assert scene.cycles.samples==24 and abs(scene.view_settings.exposure+.35)<1e-6 and scene.view_settings.view_transform=='AgX';assert bg.inputs['Color'].links[0].from_node.bl_idname=='ShaderNodeRGBToBW';expanded=folder/'expanded-core.py';assert not expanded.exists();expanded.write_text(source,encoding='utf-8');m={'view':view,'record':row,'adapter_sha256':sha(__file__),'control_manifest':str(control),'control_manifest_sha256':sha(control),'expanded_core':str(expanded),'expanded_core_sha256':sha(expanded),'only_worldstrength_and_owned_output_changed':True,'observed_lighting':{'world_strength':bg.inputs['Strength'].default_value,'sun_energy':sun.data.energy,'sun_angle':sun.data.angle,'sun_rotation_euler':list(sun.rotation_euler),'sun_color':list(sun.data.color),'exposure':scene.view_settings.exposure,'view_transform':scene.view_settings.view_transform,'samples':scene.cycles.samples,'resolution':[scene.render.resolution_x,scene.render.resolution_y],'sky_input':'ShaderNodeRGBToBW'},'purpose':'Diagnostic-onlylowerambientfill. Exact118modelsandmaterials,nogeometrychange,nophotolightcalibration,nogameintegration.'};p=folder/'manifest.json';assert not p.exists();p.write_text(json.dumps(m,indent=2),encoding='utf-8')
    for r in c['source_models']:assert sha(r['path'])==r['sha256']
    print('AMBIENT119_CAPTURE_OK',view,p,m['observed_lighting'],flush=True)


if __name__=='__main__':main()
