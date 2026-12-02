"""110 normal-only granular finish inspection, fixedcamera/light."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65/equal-window102'
OUT=BASE.parent/'environment110';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
accepted=json.loads((BASE/'user-ta-certo.json').read_text());source_model=next(x for x in accepted['models'] if x['case']=='closed');assert sha(source_model['path'])==source_model['sha256'];case=os.environ.get('GRAIN110_CASE','after');assert case in ('before','after');model={'path':str((OUT if case=='after' else OUT.parent/'environment109')/'candidate/closed/bloco_baixo_video_envelhecido.glb')};model['sha256']=sha(model['path'])
folder=OUT/'captures-side'/case;assert not folder.exists()
ADAPTER=Path(__file__).with_name('render_canopy65.py');source=ADAPTER.read_text()
def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)
replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(Path(model['path']).parent))
replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","(('side_detail',Vector((0,-1,0)),1),)")
poses="            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),"
replace(poses,"            'side_detail': ((7.45,-6.40,4.85),(8.083,-4.49,4.70),65),")
ns={'__file__':str(ADAPTER),'__name__':'environment110_capture'};exec(compile(source,str(ADAPTER),'exec'),ns)
p=folder/'manifest.json';m=json.loads(p.read_text());assert m['record']['model_sha256']==model['sha256'];m['grain_detail110_adapter_sha256']=sha(__file__);m['purpose']='Actual109before/110afternormal-onlygrainclose,samecamera/lightABand109siderimview. Allgeometry/color/roughness/returns104unchanged, notreferencealignmentorscandimensions.';p.write_text(json.dumps(m,indent=2),encoding='utf-8');assert sha(model['path'])==model['sha256'];print('GRAIN_DETAIL110_CAPTURE_OK',p,flush=True)

# Read the effective importer graph after the actual GLB render, no shader edit.
bpy=ns['bpy'];active={slot.material for obj in bpy.context.scene.objects if obj.type=='MESH' for slot in obj.material_slots if slot.material is not None};probes=[]
for name,expected_size,expected_strength in (('first_window_environment103_fine_stucco',2048 if case=='after' else 1024,1.0),('first_window_returns104_light_mineral',1024,.12)):
    mats=[x for x in active if x.name==name];assert len(mats)==1;m0=mats[0];normal=[n for n in m0.node_tree.nodes if n.type=='NORMAL_MAP'];assert len(normal)==1;n=normal[0];assert abs(n.inputs['Strength'].default_value-expected_strength)<1e-6;links=list(n.inputs['Color'].links);assert len(links)==1;texture=links[0].from_node;assert texture.type=='TEX_IMAGE' and texture.image is not None;image=texture.image;assert list(image.size)==[expected_size,expected_size];assert image.colorspace_settings.name=='Non-Color';assert any(l.from_node==n and l.to_socket.name=='Normal' for l in m0.node_tree.links);probes.append({'material':name,'normal_strength':n.inputs['Strength'].default_value,'image':image.name,'resolution':list(image.size),'color_space':image.colorspace_settings.name,'normal_output_connected':True})
payload=json.loads(p.read_text());payload['effective_imported_normals']=probes;p.write_text(json.dumps(payload,indent=2),encoding='utf-8');print('GRAIN110_EFFECTIVE_NORMAL_PROBE',probes,flush=True)
