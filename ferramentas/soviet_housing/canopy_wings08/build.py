"""Restore only transverse wing inclination on the delivered level canopy."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import struct
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/canopy-wings08'
spec=importlib.util.spec_from_file_location('wings08_reader',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
NAMES={'entry_primary_canopy_top_finish75','entry_group_16_0','entry_group_2_0'}
HINGE=float(np.float32(1.61))
SLOPE=.12/.69


def clip(poly,plane,positive):
    output=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da=a['POSITION'][0]-plane;db=b['POSITION'][0]-plane
        ina=da>=0 if positive else da<=0
        inb=db>=0 if positive else db<=0
        if ina:output.append(a)
        if ina!=inb:
            t=da/(da-db)
            corner={key:a[key]+t*(b[key]-a[key]) for key in a}
            corner['POSITION'][0]=plane
            normal=corner['NORMAL'];normal/=np.linalg.norm(normal)
            tangent=corner['TANGENT'][:3];tangent-=normal*np.dot(normal,tangent);tangent/=np.linalg.norm(tangent)
            corner['TANGENT']=np.r_[tangent,1.0 if corner['TANGENT'][3]>=0 else -1.0]
            output.append(corner)
    return output


def append(doc,blob,data,kind,index=False):
    a=np.asarray(data,dtype='<u4' if index else '<f4')
    blob.extend(b'\0'*(-len(blob)%4));vi=len(doc['bufferViews'])
    doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':a.nbytes,'target':34963 if index else 34962});blob.extend(a.tobytes())
    accessor={'bufferView':vi,'componentType':5125 if index else 5126,'count':len(a),'type':kind}
    if kind=='VEC3':accessor.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    ai=len(doc['accessors']);doc['accessors'].append(accessor);return ai


def correct(path):
    old,binary=qa.read(path);doc=copy.deepcopy(old);blob=bytearray(binary);counts={}
    top_node=next(n for n in old['nodes'] if n['name']=='entry_primary_canopy_top_finish75')
    top_prim=old['meshes'][top_node['mesh']]['primitives'][0]
    top_xyz=qa.values(old,binary,top_prim['attributes']['POSITION']).astype(float)+top_node.get('translation',[0,0,0])
    left=float(top_xyz[top_xyz[:,0]<0,0].max())
    right=float(top_xyz[top_xyz[:,0]>0,0].min())
    for ni,node in enumerate(old['nodes']):
        if node['name'] not in NAMES:continue
        offset=np.asarray(node.get('translation',[0,0,0]),dtype=float)
        mesh=copy.deepcopy(old['meshes'][node['mesh']]);emitted=0
        for pi,p in enumerate(mesh['primitives']):
            indices=qa.values(old,binary,p['indices']).astype(int).reshape(-1,3)
            attrs={k:qa.values(old,binary,ai).astype(float) for k,ai in p['attributes'].items()}
            attrs['POSITION']+=offset
            result={k:[] for k in attrs}
            for ix in indices:
                tri=[{k:a[i].copy() for k,a in attrs.items()} for i in ix]
                # Preserve exact original triangles wholly in central strip.
                if all(left<=v['POSITION'][0]<=right for v in tri):
                    pieces=[(0,tri)]
                else:
                    pieces=[(-1,clip(tri,left,False)),(0,clip(clip(tri,left,True),right,False)),(1,clip(tri,right,True))]
                for side,poly in pieces:
                    for i in range(1,len(poly)-1):
                        corners=copy.deepcopy([poly[0],poly[i],poly[i+1]])
                        before=np.asarray([v['POSITION'] for v in corners])
                        if np.linalg.norm(np.cross(before[1]-before[0],before[2]-before[0]))<1e-12:continue
                        for v in corners:
                            if side:
                                x=v['POSITION'][0]
                                v['POSITION'][1]-=SLOPE*side*(x-(right if side>0 else left))
                                # Piecewise-affine covector transform; unchanged centre.
                                n=v['NORMAL'];t=v['TANGENT'];n=np.array([n[0]+side*SLOPE*n[1],n[1],n[2]])
                                n/=np.linalg.norm(n)
                                tv=t[:3].copy();tv[1]-=side*SLOPE*tv[0];tv-=n*np.dot(n,tv);tv/=np.linalg.norm(tv)
                                v['NORMAL']=n;v['TANGENT']=np.r_[tv,t[3]]
                            v['POSITION']-=offset
                        # Clipping must be judged in the actual exported FLOAT
                        # coordinates: zero-width rounding slivers aren't faces.
                        exported=np.asarray([v['POSITION'] for v in corners],dtype='<f4').astype(float)
                        if np.linalg.norm(np.cross(exported[1]-exported[0],exported[2]-exported[0]))<=1e-12:continue
                        for v in corners:
                            for k in result:result[k].append(v[k])
                        emitted+=1
            replacement=copy.deepcopy(p);replacement['attributes']={}
            for k,a in result.items():
                kind=old['accessors'][p['attributes'][k]]['type']
                replacement['attributes'][k]=append(doc,blob,a,kind)
            replacement['indices']=append(doc,blob,np.arange(len(result['POSITION'])),'SCALAR',True)
            mesh['primitives'][pi]=replacement
        doc['nodes'][ni]['mesh']=len(doc['meshes']);doc['meshes'].append(mesh);counts[node['name']]=emitted
    assert set(counts)==NAMES
    blob.extend(b'\0'*(-len(blob)%4));doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4)
    data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
    return data,counts


def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target==UNIT.resolve() or not target.is_relative_to(UNIT.resolve()):raise RuntimeError('Fresh owned wing output required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for path,h in claim['protected'].items():assert qa.sha(path)==h,path
    assert qa.sha(claim['source_model'])==claim['source_sha256']
    data,counts=correct(claim['source_model']);target.mkdir();model=target/'secao_centro_reto_abas_inclinadas.glb'
    with model.open('xb') as f:f.write(data)
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'model':str(model),'sha256':qa.sha(model),'source_sha256':claim['source_sha256'],'changed_nodes':counts,'centre_top_y':2.53,'wing_drop_per_x':SLOPE,'scope':claim['scope'],'appearance_approval':False,'campaign_integration':False},f,indent=2)
    print('WINGS08_BUILT',qa.sha(model),counts)

if __name__=='__main__':main()
