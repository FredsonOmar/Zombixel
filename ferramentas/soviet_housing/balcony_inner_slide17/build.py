"""JSON-transform/animation correction only; preserve every existing mesh/map byte."""
from pathlib import Path
import copy,importlib.util,json,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
s=importlib.util.spec_from_file_location('inner17_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py');assert s and s.loader
q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target not in [(UNIT/n).resolve() for n in ['candidate','repeat']]:raise RuntimeError('Fresh owned candidate/repeat required')
    c=json.loads((UNIT/'claim.json').read_text());assert (c['owner'],c['unit'])==('soviet-housing-conversation-video-exterior','balcony-inner-slide17')
    for p,h in c['protected'].items():assert q.sha(p)==h,p
    assert q.sha(c['source_variant'])==c['source_sha256']
    old,original=q.read(c['source_variant']);d=copy.deepcopy(old);blob=bytearray(original)
    names={n['name']:i for i,n in enumerate(d['nodes'])}
    for name in ['Win16SlideLeft','Win16SlideRight','Win16TrackBottomOuter','Win16TrackTopOuter']:
        n=d['nodes'][names[name]];assert n.get('translation',[0,0,0])==[0,0,0];n['translation']=[0,0,-.120]
    clip=d['animations'][0];assert clip['name']=='BalconySlideOpen'
    for channel in clip['channels']:
        sampler=clip['samplers'][channel['sampler']];values=q.values(old,original,sampler['output']).copy();assert np.all(values[:,2]==0)
        values[:,2]=np.float32(-.120);raw=values.astype('<f4').tobytes();blob.extend(b'\0'*(-len(blob)%4));vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(raw)});blob.extend(raw)
        ai=len(d['accessors']);d['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(values),'type':'VEC3','min':values.min(0).tolist(),'max':values.max(0).tolist()});sampler['output']=ai
    blob.extend(b'\0'*(-len(blob)%4));d['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(d,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4)
    raw=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
    target.mkdir();path=target/'glazed_slide4.glb'
    with path.open('xb') as f:f.write(raw)
    q.resource_check(path)
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'model':str(path),'sha256':q.sha(path),'source_sha256':c['source_sha256'],'changed_rest_nodes':4,'changed_animation_outputs':2,'meshes_maps_materials_exact':True,'delta_z':-.120,'appearance_approval':False},f,indent=2)
    print('INNER17_BUILT',q.sha(path))
if __name__=='__main__':main()
