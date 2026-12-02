"""Light-only76: unchanged GLB75, camera70 and materials; sun chromaticity trial.
Weighted linear RGB emission sum is normalized, not a physical lux claim.
Sky/world, sun direction/angular size, exposure, ground and samples stay fixed.
"""
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
STUDY=BASE/'light-chroma76'
ADAPTER=Path(__file__).with_name('render_finish75.py')
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
case=os.environ.get('LIGHT76_CASE','baseline')
if case not in ('baseline','warm_sun'):
    raise ValueError('Unknown light76 case')
claim=json.loads((STUDY/'claim.json').read_text())
if claim['owner']!='soviet-housing-conversation-video-exterior':
    raise RuntimeError('Light76 owner changed')
for row in claim['models']:
    assert sha(row['path'])==row['sha256']
folder=STUDY/case
assert not folder.exists(),'Fresh case directory required'
colour=(1.0,1.0,1.0) if case=='baseline' else (1.0,.86,.70)
luma=sum(a*b for a,b in zip(colour,(.2126,.7152,.0722)))
energy=1.0/luma
source=ADAPTER.read_text()

def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)

# Change the renderer's one sun-colour contract, not the model material.
anchor='source=ADAPTER.read_text()'
old="replace('sun_data.energy = 3.5','sun_data.energy = 1.0')"
new="replace('sun_data.energy = 3.5', %r)"%('sun_data.energy = '+repr(energy)+'\n    sun_data.color = '+repr(colour))
injected=anchor+'\nassert source.count(%r)==1\nsource=source.replace(%r,%r,1)'%(old,old,new)
replace(anchor,injected)
replace("\"folder = ROUND/'roof-finish75/capture'\"",'"folder = ROUND/\'light-chroma76/%s\'"'%case)
replace("path=OUT/'capture/manifest.json'","path=Path(%r)/'manifest.json'"%str(folder))
replace("manifest['purpose']='Approximate reference top camera, candidate75 rooftop finish with fixed camera70. Only roof top finish changes; camera/geometry/light fixed; not recovered original lens.'", "manifest['purpose']='Light76 camera70 comparison: unchanged75geometry/materials, sun RGB only with normalized weighted linear RGB emission. No real light/lux/CCT recovery.'")
namespace={'__file__':str(ADAPTER),'__name__':'light76_adapter'}
exec(compile(source,str(ADAPTER),'exec'),namespace)
scene=namespace['scene']
suns=[obj for obj in scene.objects if obj.type=='LIGHT' and obj.data.type=='SUN']
assert len(suns)==1
sun=suns[0]
actual_colour=list(sun.data.color)
assert max(abs(a-b) for a,b in zip(actual_colour,colour))<1e-6
assert abs(sun.data.energy-energy)<1e-6
for row in claim['models']:
    assert sha(row['path'])==row['sha256']
path=folder/'manifest.json'
manifest=json.loads(path.read_text())
manifest['light76_adapter_sha256']=sha(__file__)
manifest['light76_case']=case
manifest['sun_state']={'colour_linear_rgb':actual_colour,'energy':float(sun.data.energy),
                       'weighted_rgb_sum':sum(a*b for a,b in zip(actual_colour,(.2126,.7152,.0722)))*sun.data.energy,
                       'angle':float(sun.data.angle),'matrix_world':[list(row) for row in sun.matrix_world]}
manifest['world_strength']=float(scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value)
manifest['exposure']=float(scene.view_settings.exposure)
manifest['samples']=scene.cycles.samples
manifest['sun_chroma_note']='Weighted linear RGB sum is a comparison control, not measured radiance or physical lux equality.'
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('LIGHT76_CAPTURE_OK',case,actual_colour,energy,flush=True)
