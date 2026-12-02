"""Separate open94inspection copy; no hinge mechanism/interior inferred."""
from pathlib import Path
import copy,hashlib,json,math,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-frame94/open-inspection'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('OPEN94_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned inspection output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for row in c['closed_models']:assert sha(row['path'])==row['sha256']
    receipt=OUT.parent/'delivery94.json';assert sha(receipt)==c['delivery94_sha256']
    for p,dig in json.loads(receipt.read_text())['sources'].items():assert sha(p)==dig
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='open94_buffers');rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='open94_read')['accessor'];tx=runpy.run_path(str(Path(__file__).with_name('build_fit91.py')),run_name='open94_tx')['transform']
    old,original=helper['read'](c['source']['path']);doc=copy.deepcopy(old);blob=original
    right=[]
    for name in ('primary_entrance_brown_leaf','primary_right_leaf_inset89'):
        mi=next(i for i,m in enumerate(old['meshes']) if m['name']==name);right.append((mi,0))
    pulls=[]
    for mi,m in enumerate(old['meshes']):
        for pi,p in enumerate(m['primitives']):
            if old['materials'][p['material']]['name']!='galvanized_steel':continue
            ps=rd(old,original,p['attributes']['POSITION']);ids=rd(old,original,p['indices']).reshape(-1,3);v=ps[ids].reshape(-1,3)
            if len(ids)==28 and (v[:,0]>7.55).all() and (v[:,0]<7.75).all() and (v[:,1]>1.70).all() and (v[:,1]<1.76).all() and (v[:,2]>4.28).all() and (v[:,2]<4.34).all():pulls.append((mi,pi))
    assert len(pulls)==1;right+=pulls
    leftmi=next(i for i,m in enumerate(old['meshes']) if m['name']=='primary_left_mirrored_door90');left=[(leftmi,i) for i in range(3)]
    for slots,angle,x in ((right,75.,8.178),(left,-75.,6.822)):
        a=math.radians(angle);s,z=math.sin(a),math.cos(a);matrix=np.array(((z,0,s),(0,1,0),(-s,0,z)));pivot=np.array((x,0,4.27));offset=pivot-matrix@pivot
        for mi,pi in slots:
            p=old['meshes'][mi]['primitives'][pi];q,blob=tx(doc,blob,old,original,p,rd,helper['append'],matrix,offset);doc['meshes'][mi]['primitives'][pi]=q
    doc['nodes'][0]['extras']['open94_inspection']={'scope':c['scope'],'degrees':[75,-75],'pivots_xz':[[8.178,4.27],[6.822,4.27]],'not_hinge_or_clearance_validation':True}
    doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
    target.mkdir();p=target/Path(c['source']['path']).name
    with p.open('xb') as f:f.write(data)
    for row in c['closed_models']:assert sha(row['path'])==row['sha256']
    print('OPEN94_MODEL',p,sha(p),flush=True)


if __name__=='__main__':main()
