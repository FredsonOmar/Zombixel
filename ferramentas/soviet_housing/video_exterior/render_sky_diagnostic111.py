"""111 presentation-only sky-chroma diagnostic on exact110GLB; do not repaint."""
from pathlib import Path
import ast,hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment111';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
for k in ('source_delivery','accepted_window','reference'):assert sha(c[k])==c[k+'_sha256']
for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
model=next(row for row in c['source_models'] if row['case']=='closed');assert sha(model['path'])==model['sha256'];view=os.environ.get('LIGHT111_VIEW','grain');assert view in ('general','grain');folder=OUT/('capture-'+view);assert not folder.exists()
ADAPTER=Path(__file__).with_name('render_canopy65.py');source=ADAPTER.read_text()

def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)

replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(Path(model['path']).parent))
replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
label='detail' if view=='general' else 'side_detail';pose="((5.20,-8.60,4.00),(7.50,-4.20,4.725),65)" if view=='general' else "((7.45,-6.40,4.85),(8.083,-4.49,4.70),65)"
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","((%r,Vector((0,-1,0)),1),)"%label)
poses="            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),"
replace(poses,'            %r: %s,'%(label,pose))
old="    scene.world.node_tree.links.new(sky.outputs['Color'],background.inputs['Color'])"
new="    sky_bw=scene.world.node_tree.nodes.new('ShaderNodeRGBToBW')\n    scene.world.node_tree.links.new(sky.outputs['Color'],sky_bw.inputs[0])\n    scene.world.node_tree.links.new(sky_bw.outputs[0],background.inputs['Color'])"
anchor="namespace={'__file__':str(CORE),'__name__':'canopy65_inspection'}";replace(anchor,'replace(%r,%r)\n'%(old,new)+anchor)

def expand_only(text,filename):
    # Execute only existing read-only string setup, never the core renderer or
    # scene operations. A reused control folder is expected, not a new capture.
    nodes=[]
    for node in ast.parse(text).body:
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='exec':break
        if isinstance(node,ast.Assert) and ast.unparse(node.test)=='not folder.exists()':continue
        nodes.append(node)
    env={'__file__':str(filename),'__name__':'read_only_capture_source_expansion111'};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(filename),'exec'),env);return env

control=Path(__file__).with_name('render_environment110.py' if view=='general' else 'render_grain_detail110.py')
previous_case=os.environ.get('GRAIN110_CASE');os.environ['GRAIN110_CASE']='after'
try:control_setup=expand_only(control.read_text(),control);control_core=expand_only(control_setup['source'],ADAPTER)['source']
finally:
    if previous_case is None:os.environ.pop('GRAIN110_CASE',None)
    else:os.environ['GRAIN110_CASE']=previous_case
actual_core=expand_only(source,ADAPTER)['source'];control_out=control_setup['folder'];control_anchor='OUT = Path(%r)'%str(control_out);assert control_core.count(control_anchor)==1;expected_core=control_core.replace(control_anchor,'OUT = Path(%r)'%str(folder),1);assert actual_core.count(new)==1;assert actual_core.replace(new,old,1)==expected_core,'Only sky chroma block and capture output may differ from exact110 renderer'
ns={'__file__':str(ADAPTER),'__name__':'sky_chroma_diagnostic111'};exec(compile(source,str(ADAPTER),'exec'),ns)
p=folder/'manifest.json';m=json.loads(p.read_text());assert m['record']['model_sha256']==model['sha256'];bpy=ns['bpy'];scene=bpy.context.scene;nodes=scene.world.node_tree.nodes;bg=next(n for n in nodes if n.type=='BACKGROUND');bw=[n for n in nodes if n.bl_idname=='ShaderNodeRGBToBW'];assert len(bw)==1;bw=bw[0];assert bg.inputs['Color'].links[0].from_node==bw and bw.inputs[0].links[0].from_node.type=='TEX_SKY';assert abs(bg.inputs['Strength'].default_value-.25)<1e-7;sun=[o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN'];assert len(sun)==1;sun=sun[0];assert abs(sun.data.energy-1)<1e-7 and abs(sun.data.angle-.20)<1e-7;assert scene.cycles.samples==24 and list((scene.render.resolution_x,scene.render.resolution_y))==[1200,900] and scene.view_settings.view_transform=='AgX' and abs(scene.view_settings.exposure+.35)<1e-6
assert ns['source']==actual_core;expanded=folder/'expanded-core.py';assert not expanded.exists();expanded.write_text(actual_core,encoding='utf-8');m['allowed_difference_proof']={'control_adapter':str(control),'control_adapter_sha256':sha(control),'control_core_after_output_normalization_sha256':hashlib.sha256(expected_core.encode('utf-8')).hexdigest(),'expanded_core':str(expanded),'expanded_core_sha256':sha(expanded),'exact_except_sky_chroma_and_owned_output_path':True,'verified_before_render':True}
m['sky_diagnostic111_adapter_sha256']=sha(__file__);m['baseline_lighting_contract_historical']=m.pop('lighting');m['lighting']='DIAGNOSTIC: only Nishita sky chroma removed through RGBToBW; sky spatial distribution/sun/ground/strength/exposure unchanged. Not calibrated photo lighting.';m['purpose']='Exact110GLBunchanged, presentation-only111; no materialwarmthfix/noreferencewhitebalance. Retain110originalABandallassetbytes.';m['observed_world_graph']={'path':['ShaderNodeTexSky','ShaderNodeRGBToBW','ShaderNodeBackground'],'world_strength':bg.inputs['Strength'].default_value,'sun_energy':sun.data.energy,'sun_angle':sun.data.angle,'sun_rotation_euler':list(sun.rotation_euler),'sun_color':list(sun.data.color),'view_transform':scene.view_settings.view_transform,'exposure':scene.view_settings.exposure,'samples':scene.cycles.samples,'resolution':[scene.render.resolution_x,scene.render.resolution_y]};p.write_text(json.dumps(m,indent=2),encoding='utf-8')
for row in c['source_models']:assert sha(row['path'])==row['sha256']
print('SKY_DIAGNOSTIC111_CAPTURE_OK',view,p,m['observed_world_graph'],flush=True)
