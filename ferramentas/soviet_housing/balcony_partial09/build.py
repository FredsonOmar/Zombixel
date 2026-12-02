"""One partial-cladding/open-bar derivative; old four libraries untouched."""
from pathlib import Path
import copy
import importlib.util
import json
import struct
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-partial09'
spec=importlib.util.spec_from_file_location('partial09_read',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)


def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target==UNIT.resolve() or not target.is_relative_to(UNIT.resolve()):raise RuntimeError('Fresh owned partial09 destination required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert qa.sha(claim['source_model'])==claim['source_sha256']
    for path,h in claim['protected'].items():assert qa.sha(path)==h,path
    old,binary=qa.read(claim['source_model']);doc=copy.deepcopy(old);blob=bytearray(binary)
    names={n['name']:i for i,n in enumerate(old['nodes'])}
    left=names['lower_side_-1'];doc['scenes'][0]['nodes'].remove(left)

    def append(values,kind):
        a=np.asarray(values,dtype='<f4');blob.extend(b'\0'*(-len(blob)%4));vi=len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':a.nbytes,'target':34962});blob.extend(a.tobytes())
        acc={'bufferView':vi,'componentType':5126,'count':len(a),'type':kind}
        if kind=='VEC3':acc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        ai=len(doc['accessors']);doc['accessors'].append(acc);return ai

    def cloned_mesh(source_node,name,scale,shift):
        mesh=copy.deepcopy(old['meshes'][source_node['mesh']]);mesh['name']=name
        for p in mesh['primitives']:
            attrs=p['attributes'];pos=qa.values(old,binary,attrs['POSITION']).astype(float)*np.asarray(scale)+np.asarray(shift)
            normal=qa.values(old,binary,attrs['NORMAL']).astype(float)
            tangent=qa.values(old,binary,attrs['TANGENT']).astype(float)
            normal/=np.asarray(scale);normal/=np.linalg.norm(normal,axis=1)[:,None]
            t=tangent[:,:3]*np.asarray(scale);t-=normal*np.sum(t*normal,axis=1)[:,None];t/=np.linalg.norm(t,axis=1)[:,None]
            uv=np.empty((len(pos),2))
            for i,n in enumerate(normal):
                axes=(2,1) if abs(n[0])>.5 else ((0,2) if abs(n[1])>.5 else (0,1))
                uv[i]=pos[i,list(axes)]
            for key,a,kind in [('POSITION',pos,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',np.column_stack((t,tangent[:,3])),'VEC4'),('TEXCOORD_0',uv,'VEC2')]:attrs[key]=append(a,kind)
        mi=len(doc['meshes']);doc['meshes'].append(mesh);return mi

    # Keep a right-front infill, expose the rest of the existing guard.
    front=doc['nodes'][names['lower_front']];factor=(1.07-.18)/2.14
    front['mesh']=cloned_mesh(old['nodes'][names['lower_front']],'partial09_front_infill',(factor,1,1),(.18+1.07*factor,0,0))
    template=old['nodes'][names['guard_post_0']]
    added=[]
    for i,x in enumerate((-.95,-.77,-.59,-.41,-.23)):
        name=f'partial09_bar_front_{i}';mesh=cloned_mesh(template,name,(.45,1,.4),(x,0,5.32*(1-.4)))
        doc['nodes'].append({'name':name,'mesh':mesh});doc['scenes'][0]['nodes'].append(len(doc['nodes'])-1);added.append(name)
    for i,z in enumerate((4.61,4.79,4.97,5.15)):
        name=f'partial09_bar_side_{i}';mesh=cloned_mesh(template,name,(.45,1,.4),(-1.10,0,z-5.32*.4))
        doc['nodes'].append({'name':name,'mesh':mesh});doc['scenes'][0]['nodes'].append(len(doc['nodes'])-1);added.append(name)
    blob.extend(b'\0'*(-len(blob)%4));doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4)
    raw=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
    target.mkdir();model=target/'open_partial.glb'
    with model.open('xb') as f:f.write(raw)
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'model':str(model),'sha256':qa.sha(model),'source_sha256':claim['source_sha256'],'added_bars':added,'removed_active_node':'lower_side_-1','changed_node':'lower_front','scope':claim['scope'],'appearance_approval':False,'campaign_integration':False},f,indent=2)
    print('PARTIAL09_BUILT',qa.sha(model),len(added))


if __name__=='__main__':main()
