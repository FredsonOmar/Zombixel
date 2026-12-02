"""Joint93: actual paired leaves meet; remove rejected92patch meshes.
Shell/inset fit only; handles/frame/material/top stay fixed. No inserted central filler.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-joint93'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('JOINT93_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned93 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','top_approval','previous_delivery'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    prev=json.loads(Path(c['previous_delivery']).read_text())
    for p,digest in prev['sources'].items():assert sha(p)==digest
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='joint93_buffers');reader=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='joint93_accessor')['accessor'];transform=runpy.run_path(str(Path(__file__).with_name('build_fit91.py')),run_name='joint93_transform')['transform'];outputs=[]
    for row in c['before92_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original
        assert all(m['name'].startswith('primary_door92_') for m in doc['meshes'][-7:])
        assert all(n['name'].startswith('primary_door92_') for n in doc['nodes'][-7:])
        removed=[m['name'] for m in doc['meshes'][-7:]]
        doc['meshes']=doc['meshes'][:-7];doc['nodes']=doc['nodes'][:-7];doc['nodes'][0]['children']=doc['nodes'][0]['children'][:-7]
        right_indices=[next(i for i,m in enumerate(old['meshes']) if m['name']==name) for name in ('primary_entrance_brown_leaf','primary_right_leaf_inset89')]
        shell=old['meshes'][right_indices[0]]['primitives'][0];pos=reader(old,original,shell['attributes']['POSITION']);lo=pos.min(axis=0).astype(float);hi=pos.max(axis=0).astype(float)
        lower,upper=np.asarray(c['right_leaf_bounds'],dtype=float);a=np.diag(((upper[0]-lower[0])/(hi[0]-lo[0]),(upper[1]-lower[1])/(hi[1]-lo[1]),1.));b=np.array((lower[0]-a[0,0]*lo[0],lower[1]-a[1,1]*lo[1],0.));rightparts=[]
        for mi in right_indices:
            p=old['meshes'][mi]['primitives'][0];q,blob=transform(doc,blob,old,original,p,reader,helper['append'],a,b);doc['meshes'][mi]['primitives'][0]=q;rightparts.append(q)
        snapshot=copy.deepcopy(doc);snapshot_blob=blob;left=next(m for m in doc['meshes'] if m['name']=='primary_left_mirrored_door90')
        assert len(left['primitives'])==3
        for i,p in enumerate(rightparts):
            q,blob=transform(doc,blob,snapshot,snapshot_blob,p,reader,helper['append'],np.diag((-1.,1.,1.)),np.array((15.,0.,0.)),mirror=True);left['primitives'][i]=q
        doc['nodes'][0]['extras']['door_joint93']={'scope':c['scope'],'removed92meshes':removed,'joint_plane_x':7.5,'active_central_filler':False,'supersedes':'door_closure92: rejected by user as filler/mass. Historical metadata retained, no92closuresactive.'}
        doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob;outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('JOINT93_MODEL',p,sha(p),flush=True)
    for row in c['before92_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
