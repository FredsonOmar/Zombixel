"""Extract the resolved 18m section from the frozen local GLB, no engine import."""
from pathlib import Path
import copy, hashlib, json, struct, sys
import numpy as np
import caps

ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/khrushchyovka-section01'
LO,HI=-.15,17.85

def clip_polygon(poly, plane, greater):
    if not poly:return []
    out=[]
    for a,b in zip(poly[-1:]+poly[:-1],poly):
        ax=a['POSITION'][0]; bx=b['POSITION'][0]
        ia=ax>=plane if greater else ax<=plane
        ib=bx>=plane if greater else bx<=plane
        if ia!=ib:
            t=(plane-ax)/(bx-ax)
            v={k:a[k]+t*(b[k]-a[k]) for k in a}
            v['POSITION'][0]=plane
            out.append(v)
        if ib:out.append(b)
    return out

def append(doc,blob,values,kind,component,target):
    values=np.asarray(values,dtype='<f4' if component==5126 else '<u4')
    blob.extend(b'\0'*(-len(blob)%4)); offset=len(blob); raw=values.tobytes();blob.extend(raw)
    vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(raw),'target':target})
    a={'bufferView':vi,'componentType':component,'count':len(values),'type':kind}
    if kind=='VEC3' and target==34962:a.update(min=values.min(axis=0).tolist(),max=values.max(axis=0).tolist())
    ai=len(doc['accessors']);doc['accessors'].append(a);return ai

def body(source_doc,source_blob):
    doc=copy.deepcopy(source_doc);blob=bytearray(source_blob); counts={'retained':0,'crossing':0,'cut_triangles':0,'outside':0,'degenerate_cut_discarded':0};newmeshes=[];mapping={}
    for mi,mesh in enumerate(source_doc['meshes']):
        ps=[]
        for prim in mesh['primitives']:
            if prim.get('mode',4)!=4:raise ValueError('non-triangle primitive')
            idx=caps._array(source_doc,source_blob,prim['indices']).reshape(-1,3)
            arrays={k:caps._array(source_doc,source_blob,v) for k,v in prim['attributes'].items()}
            x=arrays['POSITION'][idx][:,:,0].astype('f8'); inside=(x>=LO).all(axis=1)&(x<=HI).all(axis=1)
            outside=(x<LO).all(axis=1)|(x>HI).all(axis=1)
            crosses=~(inside|outside);counts['retained']+=int(inside.sum());counts['outside']+=int(outside.sum());counts['crossing']+=int(crosses.sum())
            kept=idx[inside]; unique,remap=np.unique(kept.reshape(-1),return_inverse=True)
            vals={k:list(a[unique].astype('f8')) for k,a in arrays.items()}; indices=list(remap)
            for tri in idx[crosses]:
                poly=[{k:a[i].astype('f8').copy() for k,a in arrays.items()} for i in tri]
                poly=clip_polygon(clip_polygon(poly,LO,True),HI,False)
                for j in range(1,len(poly)-1):
                    corners=[copy.deepcopy(poly[0]),copy.deepcopy(poly[j]),copy.deepcopy(poly[j+1])]
                    a,b,c=[v['POSITION'] for v in corners]
                    if np.linalg.norm(np.cross(b-a,c-a))<1e-10:
                        counts['degenerate_cut_discarded']+=1;continue
                    for v in corners:
                        n=v['NORMAL']; n/=np.linalg.norm(n)
                        if 'TANGENT' in v:
                            t=v['TANGENT'][:3]; t-=n*np.dot(n,t); t/=np.linalg.norm(t);v['TANGENT'][3]=1 if v['TANGENT'][3]>=0 else -1
                        for k in vals: vals[k].append(v[k])
                        indices.append(len(vals['POSITION'])-1)
                    counts['cut_triangles']+=1
            if not indices:continue
            p=copy.deepcopy(prim)
            for k,old in prim['attributes'].items():
                a=source_doc['accessors'][old];v=np.asarray(vals[k],dtype='f8')
                if k=='POSITION':v[:,0]+=.15
                p['attributes'][k]=append(doc,blob,v,a['type'],5126,34962)
            p['indices']=append(doc,blob,indices,'SCALAR',5125,34963);ps.append(p)
        if ps:
            mapping[mi]=len(newmeshes);m=copy.deepcopy(mesh);m['primitives']=ps;newmeshes.append(m)
    doc['meshes']=newmeshes
    for node in doc['nodes']:
        if any(k in node for k in ('matrix','translation','rotation','scale','skin')):raise ValueError('unexpected source transform')
        if 'mesh' in node:
            old=node['mesh']
            if old in mapping:node['mesh']=mapping[old]
            else:del node['mesh']
    doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4);blob.extend(b'\0'*(-len(blob)%4))
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob,counts

def main():
    if len(sys.argv)!=2:raise ValueError('pass fresh build directory under unit/raw')
    target=Path(sys.argv[1]).resolve();raw=(UNIT/'raw').resolve()
    if not target.is_relative_to(raw) or target==raw or target.exists():raise ValueError('fresh owned raw output required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    resolution=json.loads((UNIT/'boundary-resolution.json').read_text());assert resolution['resolved_source_planes']==[LO,HI]
    source=Path(claim['source_model']);data=source.read_bytes();assert hashlib.sha256(data).hexdigest()==claim['source_sha256']==caps.SOURCE_SHA256
    doc,blob=caps._read(data);result,counts=body(doc,blob)
    target.mkdir(parents=True)
    (target/'secao_miolo.glb').write_bytes(result)
    paths=caps.export_caps(source,target)
    paths['west'].rename(target/'tampa_esquerda.glb');paths['east'].rename(target/'tampa_direita.glb')
    names=['secao_miolo.glb','tampa_esquerda.glb','tampa_direita.glb']
    manifest={'source':str(source),'source_sha256':claim['source_sha256'],'planes_source':[LO,HI],'translation_x':.15,'counts':counts,'new_closure_faces':[],'caps':'source terminal faces only; east join 0, place at 18; face-only, not watertight','retained_corner_numeric_contract':'float64(source FLOAT)+0.15 cast FLOAT','cut_attributes':'linear interpolation; only cut NORMAL/TANGENT orthonormalized','outputs':{name:hashlib.sha256((target/name).read_bytes()).hexdigest() for name in names}}
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False),encoding='utf8');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
