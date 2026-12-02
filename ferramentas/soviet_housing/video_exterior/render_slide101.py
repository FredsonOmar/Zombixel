"""101 realGLB slidingwindow, samewholewindow+centraldepthinspection."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
pause=OUT.parent/'window-first98/coordination-pause-atlas-followup.json';release=OUT.parent/'window-first98/coordination-release-atlas-followup.json'
if pause.exists():
    data=json.loads(pause.read_text());released=release.exists() and json.loads(release.read_text()).get('status')=='releasedearlybyrequester'
    assert released or datetime.now(timezone.utc)>=datetime.fromisoformat(data['until_utc']),'Authoringlaunchpause stillactive'
ADAPTER=Path(__file__).with_name('render_canopy65.py')
for case in os.environ.get('SLIDE101_CAPTURE_CASES','before,after').split(','):
    assert case in ('before','after');models=Path(c['source_models'][0]['path']).parent if case=='before' else OUT/'candidate/closed';view=os.environ.get('SLIDE101_VIEW','detail');assert view in ('detail','central_depth','depth_oblique');folder=OUT/'captures'/case/view;assert not folder.exists();source=ADAPTER.read_text()
    def replace(old,new):
        global source
        assert source.count(old)==1,old
        source=source.replace(old,new,1)
    replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
    replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
    replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(models))
    replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
    replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","((%r,Vector((0,-1,0)),1),)"%view)
    poses="            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),"
    replace(poses,"            'detail': ((5.20,-8.60,4.00),(7.50,-4.20,4.725),65),\n            'central_depth': ((6.75,-5.90,5.10),(7.36,-4.19,4.75),72),\n            'depth_oblique': ((8.15,-5.55,5.75),(7.36,-4.19,5.12),65),")
    hook="""
replace('    scene = bpy.context.scene', '''    specular98=[]
    active_materials={slot.material for obj in meshes for slot in obj.material_slots if slot.material is not None}
    for mat in sorted(active_materials,key=lambda material:material.name):
        if not mat.name.startswith(('first_window98_left_glazing','first_window98_right_glazing')):continue
        shaders=[n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
        assert len(shaders)==1
        level=shaders[0].inputs['Specular IOR Level']
        expected=.11 if mat.name.startswith('first_window98_left') else .175
        assert not level.is_linked and abs(level.default_value-expected)<1e-6,(mat.name,level.default_value,expected)
        specular98.append({'material':mat.name,'specular_ior_level':level.default_value})
    assert len(specular98)==EXPECTED_SPECULAR_COUNT,(specular98,EXPECTED_SPECULAR_COUNT)
    globals()['specular98']=specular98
    print('WINDOW98_IMPORTED_SPECULAR',specular98,flush=True)
    scene = bpy.context.scene''')
""".replace('EXPECTED_SPECULAR_COUNT',str(2))
    anchor="namespace={'__file__':str(CORE),'__name__':'canopy65_inspection'}";replace(anchor,hook+'\n'+anchor)
    ns={'__file__':str(ADAPTER),'__name__':'slide101_capture'};exec(compile(source,str(ADAPTER),'exec'),ns)
    path=folder/'manifest.json';m=json.loads(path.read_text());m['slide101_adapter_sha256']=sha(__file__);m['imported_specular_nodes']=ns['namespace']['specular98'];m['case101']=case;m['purpose']='ActualclosedGLBreimport; firstwindow101slidingplanes+centraloverlap, no motion/hiddenhardware. Samecamera/light perviewA/B; photo perspective/lightdifferent. Central_depth is extrainspectionview toexposedepth, notsourcecamera.';path.write_text(json.dumps(m,indent=2),encoding='utf-8');print('SLIDE101_CAPTURE_OK',case,view,flush=True)
