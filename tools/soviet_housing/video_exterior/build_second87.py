"""Missing second visible left leaf87. Preserve all86 resources and right leaf.
Local script-authored static recess, not measured hinge operation/interior.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/second-leaf87'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def transform(old,original,helpers,reader):
    doc=copy.deepcopy(old);blob=original
    slot=next(i for i,m in enumerate(old['materials']) if m['name']=='primary_entrance_brown_leaf')
    source=[p for mesh in old['meshes'] for p in mesh['primitives'] if p['material']==slot];assert len(source)==1
    p=source[0];ids=reader(old,original,p['indices']).ravel();assert len(ids)==84
    a=np.diag((.58/.72,1,1));offset=np.array((6.87-(.58/.72)*7.46,0,-.26))
    attrs={}
    for key,index in p['attributes'].items():
        values=reader(old,original,index)[ids].copy().astype(float)
        if key=='POSITION':values=values@a.T+offset
        elif key=='NORMAL':values=values@np.linalg.inv(a);values/=np.linalg.norm(values,axis=1)[:,None]
        elif key=='TANGENT':
            n=reader(old,original,p['attributes']['NORMAL'])[ids]@np.linalg.inv(a);n/=np.linalg.norm(n,axis=1)[:,None]
            t=values[:,:3]@a.T;t-=n*np.sum(t*n,axis=1)[:,None];t/=np.linalg.norm(t,axis=1)[:,None]
            values=np.column_stack((t,values[:,3]))
        attrs[key],blob=helpers['append'](doc,blob,values,old['accessors'][index]['type'])
    indices,blob=helpers['append'](doc,blob,np.arange(len(ids),dtype='<u4'),'SCALAR','<u4',34963)
    mesh=len(doc['meshes']);doc['meshes'].append({'name':'primary_second_door_leaf87','primitives':[{'attributes':attrs,'indices':indices,'material':slot}]})
    node=len(doc['nodes']);doc['nodes'].append({'name':'primary_second_door_leaf87','mesh':mesh,'extras':{'scope':'Visible missing dark left leaf confirmed by user; static authored recess. Reuses brown finish; no new unseen hardware or inferred hinge operation.','bounds_xyz':[[6.87,7.45],[.75,2.71],[3.985,4.035]]}});doc['nodes'][0]['children'].append(node)
    doc['nodes'][0]['extras']['second_leaf87']={'supersedes_interpretation':'door_pose86_override leftdarkopening was not an empty doorway; user corrected missing secondleaf','new_node':node,'scope':'Existing right leaf and all86geometry unchanged; additional left leaf28triangles only. Width/recess authorial, not surveyed pose. Historical86record retained.'}
    doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob


def main():
    target=Path(os.environ.get('SECOND87_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned87 target required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','top_approval','previous_delivery'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    helpers=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='second87_buffer_helpers')
    reader=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='second87_accessor_helper')['accessor']
    output=[]
    for row in c['before86_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=helpers['read'](row['path']);output.append((Path(row['path']).name,transform(doc,blob,helpers,reader)))
    target.mkdir()
    for name,data in output:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('SECOND87_MODEL',p,sha(p),flush=True)
    for row in c['before86_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
