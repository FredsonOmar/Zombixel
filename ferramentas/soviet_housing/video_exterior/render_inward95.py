"""95 renders: inward partialopening plus actual closedleaf insidehandle isolated.
No inside room invented; backside plate shown separately so it is not occluded.
"""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'inward-door95'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
assert sha(c['previous_delivery'])==c['previous_delivery_sha256']
ADAPTER=Path(__file__).with_name('render_canopy65.py')
for view in ('front','inside_detail'):
    models=OUT/'candidate'/('inward' if view=='front' else 'closed');folder=OUT/'captures'/view;assert not folder.exists();source=ADAPTER.read_text()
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
    replace(poses,"            'front': ((7.50,-12.2,2.6),(7.50,-4.84,2.0),55),\n            'inside_detail': ((7.67,-2.85,1.76),(7.67,-4.24,1.73),60),")
    if view=='inside_detail':
        # Inject only a presentation visibility filter into the in-memory core.
        hook="""
replace('    scene = bpy.context.scene', '''    kept=[]
    allowed=('primary_entrance_brown_leaf','primary_right_leaf_inset89','primary_right_inside_handle95')
    for obj in meshes:
        keep=any(obj.name.startswith(name) or obj.data.name.startswith(name) for name in allowed)
        obj.hide_render=not keep
        if keep:kept.append(obj.name)
    assert len(kept)==3,kept
    print('INSIDE95_ISOLATED_OBJECTS',kept,flush=True)
    scene = bpy.context.scene''')
"""
        anchor="namespace={'__file__':str(CORE),'__name__':'canopy65_inspection'}";replace(anchor,hook+'\n'+anchor)
    ns={'__file__':str(ADAPTER),'__name__':'inward95_capture'};exec(compile(source,str(ADAPTER),'exec'),ns)
    path=folder/'manifest.json';m=json.loads(path.read_text());m['inward95_adapter_sha256']=sha(__file__);m['view95']=view;m['purpose']='Inwardpartial35degreepose, existingbackingkept.' if view=='front' else 'Actualclosed95rightleaf undersidehandle view; allothermeshes hidden forinspectiononly, no invented interior. Camera reversed, not comparable lighting tofront.'
    path.write_text(json.dumps(m,indent=2),encoding='utf-8');print('INWARD95_CAPTURE_OK',view,flush=True)
