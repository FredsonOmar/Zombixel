"""Doorfit91: symmetric visible leaf fit, raised contained handles, local transforms.
Preserve frame/top/materials/images; source right copied to left after fitting.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-fit91'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def transform(doc,blob,old,original,p,reader,append,matrix,offset,mirror=False):
    ids=reader(old,original,p['indices']).reshape(-1,3)
    if mirror:ids=ids[:,[0,2,1]]
    ids=ids.ravel();attrs={}
    for key,index in p['attributes'].items():
        values=reader(old,original,index)[ids].astype(float).copy()
        if key=='POSITION':values=values@matrix.T+offset
        elif key=='NORMAL':
            values=values@np.linalg.inv(matrix);values/=np.linalg.norm(values,axis=1)[:,None]
        elif key=='TANGENT':
            normals=reader(old,original,p['attributes']['NORMAL'])[ids]@np.linalg.inv(matrix);normals/=np.linalg.norm(normals,axis=1)[:,None]
            tangent=values[:,:3]@matrix.T;tangent-=normals*np.sum(tangent*normals,axis=1)[:,None];tangent/=np.linalg.norm(tangent,axis=1)[:,None]
            values=np.column_stack((tangent,values[:,3]*(-1 if mirror else 1)))
        attrs[key],blob=append(doc,blob,values,old['accessors'][index]['type'])
    ix,blob=append(doc,blob,np.arange(len(ids),dtype='<u4'),'SCALAR','<u4',34963);out=copy.deepcopy(p);out['attributes']=attrs;out['indices']=ix
    return out,blob


def main():
    target=Path(os.environ.get('FIT91_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned91 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','top_approval','previous_delivery'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    prev=json.loads(Path(c['previous_delivery']).read_text())
    for p,digest in prev['sources'].items():assert sha(p)==digest
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='fit91_buffers');reader=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='fit91_accessor')['accessor'];outputs=[]
    for row in c['before90_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original;slots=[]
        for name in ('primary_entrance_brown_leaf','primary_right_leaf_inset89'):
            found=[(mi,0) for mi,m in enumerate(old['meshes']) if m['name']==name and len(m['primitives'])==1];assert len(found)==1;slots.extend(found)
        pull=[]
        for mi,m in enumerate(old['meshes']):
            for pi,p in enumerate(m['primitives']):
                if old['materials'][p['material']]['name']!='galvanized_steel':continue
                ps=reader(old,original,p['attributes']['POSITION']);ix=reader(old,original,p['indices']).reshape(-1,3);tri=ps[ix]
                hit=((tri[:,:,0]>7.4499)&(tri[:,:,0]<7.6101)&(tri[:,:,1]>1.38)&(tri[:,:,1]<1.42)&(tri[:,:,2]>4.29)&(tri[:,:,2]<4.38)).all(axis=1)
                if hit.any():assert hit.all() and len(ix)==28;pull.append((mi,pi))
        assert len(pull)==1;slots.extend(pull)
        shell=old['meshes'][slots[0][0]]['primitives'][0];positions=reader(old,original,shell['attributes']['POSITION']);left,right=float(positions[:,0].min()),float(positions[:,0].max());scale=.64/(right-left);leaf_a=np.diag((scale,1.,1.));leaf_b=np.array((7.51-scale*left,0.,0.));rightparts=[]
        for number,(mi,pi) in enumerate(slots):
            p=old['meshes'][mi]['primitives'][pi]
            if number<2:a,b=leaf_a,leaf_b
            else:
                ps=reader(old,original,p['attributes']['POSITION']);lo=ps.min(axis=0).astype(float);hi=ps.max(axis=0).astype(float);center=(lo+hi)/2;a=np.diag((1.,1.,.04/(hi[2]-lo[2])));b=np.array((7.65,1.73,4.308))-a@center
            result,blob=transform(doc,blob,old,original,p,reader,helper['append'],a,b);doc['meshes'][mi]['primitives'][pi]=result;rightparts.append(result)
        # Mirror the fitted source rather than inheriting the old off-centre left placement.
        snapshot=copy.deepcopy(doc);snapshot_blob=blob;mirrored=[]
        for p in rightparts:
            q,blob=transform(doc,blob,snapshot,snapshot_blob,p,reader,helper['append'],np.diag((-1.,1.,1.)),np.array((15.,0.,0.)),mirror=True);mirrored.append(q)
        indices=[i for i,m in enumerate(old['meshes']) if m['name']=='primary_left_mirrored_door90'];assert len(indices)==1
        doc['meshes'][indices[0]]['primitives']=mirrored
        doc['nodes'][0]['extras']['door_fit91']={'scope':c['scope'],'leaf_nominal_width':.64,'gap':.02,'assembly_center_x':7.5,'right_pull_center':[7.65,1.73,4.308],'left_pull_center':[7.35,1.73,4.308],'supersedes':'90offcentreplacement and86low edge-crossing pull; historic records retained.'}
        doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob;outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('FIT91_MODEL',p,sha(p),flush=True)
    for row in c['before90_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
