"""112 colour contrast reimport; reuse exact frozen111 expanded render recipes."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment112';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
for k in ('source_delivery','accepted_window','reference'):assert sha(c[k])==c[k+'_sha256']
for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
mode=os.environ.get('CONTRAST112_VIEW','neutral-grain');assert mode in ('neutral-grain','neutral-general','original-grain');view='general' if mode.endswith('general') else 'grain';folder=OUT/('capture-'+mode);assert not folder.exists();oldmodel=next(row for row in c['source_models'] if row['case']=='closed');assert sha(oldmodel['path'])==oldmodel['sha256'];model=OUT/'candidate/closed'/Path(oldmodel['path']).name;model_sha=sha(model)
base=OUT.parent/'environment111'/('capture-'+view)/'manifest.json';bm=json.loads(base.read_text());proof=bm['allowed_difference_proof'];assert sha(proof['expanded_core'])==proof['expanded_core_sha256'];source=Path(proof['expanded_core']).read_text();frozen=source
oldout='OUT = Path(%r)'%str(Path(proof['expanded_core']).parent);newout='OUT = Path(%r)'%str(folder);oldpath="path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(oldmodel['path']).parent);newpath="path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(model.parent)
for old,new in ((oldout,newout),(oldpath,newpath)):assert source.count(old)==1,old;source=source.replace(old,new,1)
RGB="    scene.world.node_tree.links.new(sky.outputs['Color'],background.inputs['Color'])"
BW="    sky_bw=scene.world.node_tree.nodes.new('ShaderNodeRGBToBW')\n    scene.world.node_tree.links.new(sky.outputs['Color'],sky_bw.inputs[0])\n    scene.world.node_tree.links.new(sky_bw.outputs[0],background.inputs['Color'])"
if mode=='original-grain':assert source.count(BW)==1;source=source.replace(BW,RGB,1)
normalized=source.replace(newout,oldout,1).replace(newpath,oldpath,1)
if mode=='original-grain':normalized=normalized.replace(RGB,BW,1)
assert normalized==frozen,'112 renderer must differ only by model/output paths and explicit original sky variant'
CORE=ROOT/'ferramentas/soviet_housing/render.py';ns={'__file__':str(CORE),'__name__':'coarsecontrast112_capture'};exec(compile(source,str(CORE),'exec'),ns);row=ns['render_variant']('video_envelhecido');assert row['model_sha256']==model_sha;bpy=ns['bpy'];scene=bpy.context.scene;bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');incoming=bg.inputs['Color'].links[0].from_node;assert incoming.bl_idname==('ShaderNodeTexSky' if mode=='original-grain' else 'ShaderNodeRGBToBW');assert scene.cycles.samples==24 and abs(bg.inputs['Strength'].default_value-.25)<1e-7 and abs(scene.view_settings.exposure+.35)<1e-6;expanded=folder/'expanded-core.py';assert not expanded.exists();expanded.write_text(source,encoding='utf-8')
manifest={'mode':mode,'record':row,'adapter_sha256':sha(__file__),'frozen_control_manifest':str(base),'frozen_control_manifest_sha256':sha(base),'frozen_control_core':proof['expanded_core'],'frozen_control_core_sha256':proof['expanded_core_sha256'],'expanded_core':str(expanded),'expanded_core_sha256':sha(expanded),'exact_control_except_model_output_and_declared_sky_variant':True,'observed_background_input_node':incoming.bl_idname,'world_strength':bg.inputs['Strength'].default_value,'samples':scene.cycles.samples,'exposure':scene.view_settings.exposure,'lighting':'Same111sky-neutralDIAGNOSTIC' if mode!='original-grain' else 'Same110originalcolouredskycontrol','purpose':'112albedocontrastonly; actualGLB and unchangedgeometry/normal/roughness. Not recoveredpigmentorphotoillumination.'};p=folder/'manifest.json';assert not p.exists();p.write_text(json.dumps(manifest,indent=2),encoding='utf-8');assert sha(model)==model_sha
for r in c['source_models']:assert sha(r['path'])==r['sha256']
print('CONTRAST112_CAPTURE_OK',mode,p,flush=True)
