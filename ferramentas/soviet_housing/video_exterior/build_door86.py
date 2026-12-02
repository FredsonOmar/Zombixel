"""Selected frontal-photo2 door composition86; no animation/interior inferred.
Old85BIN prefix preserved; only primary leaf/pull replaced and kickplate removed.
"""
from pathlib import Path
import copy,hashlib,json,math,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-photo86'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ANGLE=math.radians(85)
C,S=math.cos(ANGLE),math.sin(ANGLE)
INVERSE=np.array(((C,0,S),(0,1,0),(-S,0,C)))
HINGE=np.array((6.87,0,4.22))


def accessor(doc,blob,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']];assert 'byteStride' not in v
    dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
    return np.frombuffer(blob,dtype=dtype,count=a['count']*dims,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],dims)


def selected(local,kind):
    if kind=='leaf':lo,hi=np.array((-.00001,.7499,-.02501)),np.array((1.31001,2.7101,.02501))
    elif kind=='pull':lo,hi=np.array((1.1724,1.4799,.0199)),np.array((1.2076,1.7601,.0901))
    else:lo,hi=np.array((.0599,.7699,.0249)),np.array((1.2501,.9701,.0391))
    return ((local>=lo-2e-6)&(local<=hi+2e-6)).all(axis=(1,2))


def map_spec(kind):
    if kind=='leaf':
        a=np.diag((-.72/1.31,1,1))@INVERSE
        offset=np.array((8.18,0,4.27))-a@HINGE
    else:
        # Reorient only the simple existing pull, around its own local center.
        localcenter=np.array((1.19,1.62,.055))
        turn=np.array(((0,-.16/.28,0),(-.70,0,0),(0,0,1)))
        a=turn@INVERSE;offset=np.array((7.53,1.40,4.335))-turn@localcenter-a@HINGE
    return a,offset


def transformed_primitive(doc,blob,old,original,primitive,ids,kind,append):
    a,offset=map_spec(kind);sign=-1 if np.linalg.det(a)<0 else 1
    attrs={};ids=ids[:,(0,2,1)] if sign<0 else ids
    flat=ids.ravel();normal=None
    for key,index in primitive['attributes'].items():
        values=accessor(old,original,index)[flat].copy().astype(float)
        if key=='POSITION':values=values@a.T+offset
        elif key=='NORMAL':
            values=values@np.linalg.inv(a);values/=np.linalg.norm(values,axis=1)[:,None];normal=values.copy()
        elif key=='TANGENT':
            n=accessor(old,original,primitive['attributes']['NORMAL'])[flat]@np.linalg.inv(a);n/=np.linalg.norm(n,axis=1)[:,None]
            tangent=values[:,:3]@a.T;tangent-=n*np.sum(n*tangent,axis=1)[:,None];tangent/=np.linalg.norm(tangent,axis=1)[:,None]
            values=np.column_stack((tangent,values[:,3]*sign))
        attrs[key],blob=append(doc,blob,values,old['accessors'][index]['type'])
    ix,blob=append(doc,blob,np.arange(len(flat),dtype='<u4'),'SCALAR','<u4',34963)
    result=copy.deepcopy(primitive);result['attributes']=attrs;result['indices']=ix
    return result,blob


def transform(old,original,append):
    doc=copy.deepcopy(old);blob=original;counts={'leaf':0,'pull':0,'kick':0}
    for mi,mesh in enumerate(doc['meshes']):
        primitives=[]
        for pi,primitive in enumerate(old['meshes'][mi]['primitives']):
            role=old['materials'][primitive['material']]['name']
            if role not in ('primary_entrance_brown_leaf','galvanized_steel'):primitives.append(copy.deepcopy(primitive));continue
            idx=accessor(old,original,primitive['indices']).reshape(-1,3)
            points=accessor(old,original,primitive['attributes']['POSITION'])[idx]
            local=(points-HINGE)@INVERSE.T
            kinds=('leaf',) if role=='primary_entrance_brown_leaf' else ('pull','kick')
            remove=np.zeros(len(idx),bool);extra=[]
            for kind in kinds:
                mask=selected(local,kind)
                if not mask.any():continue
                assert int(mask.sum())==28
                counts[kind]+=int(mask.sum());remove|=mask
                if kind!='kick':
                    p,blob=transformed_primitive(doc,blob,old,original,primitive,idx[mask],kind,append);extra.append(p)
            if not remove.any():primitives.append(copy.deepcopy(primitive));continue
            if (~remove).any():
                p=copy.deepcopy(primitive);p['indices'],blob=append(doc,blob,idx[~remove].ravel(),'SCALAR','<u4',34963);primitives.append(p)
            primitives.extend(extra)
        assert primitives,'No empty mesh allowed86'
        mesh['primitives']=primitives
    assert counts=={'leaf':28,'pull':28,'kick':28},counts
    doc['nodes'][0]['extras']['door_pose86_override']={'supersedes':'Primary85entrance_open_leaf/entrance_pull/door_kick_plate construction records remain historical','reference':'User selected supplied frontal photograph2','leaf_bounds_xyz':[[7.46,8.18],[.75,2.71],[4.245,4.295]],'pull_center':[7.53,1.40,4.335],'scope':'Static visible composition only, right brown leaf/left dark opening. Old kickplate removed from active geometry. No hinge mechanism, animation, operation or hidden interior reconstructed. Top79 and all other85assets unchanged.'}
    doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob


def main():
    target=Path(os.environ.get('DOOR86_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned86 target required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('top_approval','reference','previous_delivery'):assert sha(claim[key])==claim[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='door86_buffer_helpers');outputs=[]
    for row in claim['before85_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=helper['read'](row['path']);outputs.append((Path(row['path']).name,transform(doc,blob,helper['append'])))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('DOOR86_MODEL',p,sha(p),flush=True)
    for row in claim['before85_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
