"""95: inside handles on both leaves and inward static inspection copy.
Closed94 preserved, backing untouched;35degree partial opening avoids backing.
"""
from pathlib import Path
import copy,hashlib,json,math,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/inward-door95'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def encode(doc,blob):
    doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob


def main():
    target=Path(os.environ.get('INWARD95_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned95 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('previous_delivery','previous_open_delivery'):assert sha(c[key])==c[key+'_sha256']
    for row in c['closed_models']:assert sha(row['path'])==row['sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,dig in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==dig
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='inward95buffer');rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='inward95reader')['accessor'];tx=runpy.run_path(str(Path(__file__).with_name('build_fit91.py')),run_name='inward95tx')['transform']
    old,original=h['read'](c['source']['path']);doc=copy.deepcopy(old);blob=original
    right=[(next(i for i,m in enumerate(old['meshes']) if m['name']==name),0) for name in ('primary_entrance_brown_leaf','primary_right_leaf_inset89')];pulls=[]
    for mi,m in enumerate(old['meshes']):
        for pi,p in enumerate(m['primitives']):
            if old['materials'][p['material']]['name']!='galvanized_steel':continue
            ps=rd(old,original,p['attributes']['POSITION']);ids=rd(old,original,p['indices']).reshape(-1,3);v=ps[ids].reshape(-1,3)
            if len(ids)==28 and (v[:,0]>7.55).all() and (v[:,0]<7.75).all() and (v[:,1]>1.7).all() and (v[:,1]<1.76).all() and (v[:,2]>4.28).all() and (v[:,2]<4.34).all():pulls.append((mi,pi))
    assert len(pulls)==1;right+=pulls;leftmi=next(i for i,m in enumerate(old['meshes']) if m['name']=='primary_left_mirrored_door90');left=[(leftmi,i) for i in range(3)]
    for side,slots in (('right',right),('left',left)):
        mi,pi=slots[-1];p=old['meshes'][mi]['primitives'][pi];q,blob=tx(doc,blob,old,original,p,rd,h['append'],np.diag((1.,1.,-1.)),np.array((0.,0.,8.54)),mirror=True)
        index=len(doc['meshes']);name='primary_'+side+'_inside_handle95';doc['meshes'].append({'name':name,'primitives':[q]});node=len(doc['nodes']);doc['nodes'].append({'name':name,'mesh':index,'extras':{'scope':'Userrequestedinsidehandle, existingoutsideleverreflectedtooppositeside; nohiddenlockmechanism.'}});doc['nodes'][0]['children'].append(node);slots.append((index,0))
    doc['nodes'][0]['extras']['door_inside95']={'scope':c['scope'],'inside_handles':2,'triangles':56,'opening_direction':'inward','outsidehandleheightunchanged':True}
    closed=encode(doc,blob);base=copy.deepcopy(doc);baseblob=blob
    for slots,angle,x in ((right,-35.,8.178),(left,35.,6.822)):
        a=math.radians(angle);matrix=np.array(((math.cos(a),0,math.sin(a)),(0,1,0),(-math.sin(a),0,math.cos(a))));pivot=np.array((x,0,4.27));offset=pivot-matrix@pivot
        for mi,pi in slots:
            p=base['meshes'][mi]['primitives'][pi];q,blob=tx(doc,blob,base,baseblob,p,rd,h['append'],matrix,offset);doc['meshes'][mi]['primitives'][pi]=q
    doc['nodes'][0]['extras']['door_inward95_pose']={'degrees':[-35,35],'pivots_xz':[[8.178,4.27],[6.822,4.27]],'scope':'Partialinwardinspection35,existingbackingkept,nointeriororhingesinvented. Notfulltravelvalidation.'}
    opened=encode(doc,blob);target.mkdir()
    for label,data in (('closed',closed),('inward',opened)):
        folder=target/label;folder.mkdir();p=folder/Path(c['source']['path']).name
        with p.open('xb') as f:f.write(data)
        print('INWARD95_MODEL',label,p,sha(p),flush=True)
    for row in c['closed_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
