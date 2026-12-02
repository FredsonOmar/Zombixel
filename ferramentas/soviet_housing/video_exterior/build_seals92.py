"""Door92 local stop/cap closure. Preserve every91triangle/material/image.
Static cosmetic encaixe, not functional hardware, surveyed dimensions or interior.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-seals92'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def solid(lower,upper):
    x,y,z=lower;X,Y,Z=upper
    v=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    faces=[(0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(0,1,5,4),(3,7,6,2)]
    return [[v[f[i]] for i in tri] for f in faces for tri in ((0,1,2),(0,2,3))]


def main():
    target=Path(os.environ.get('SEALS92_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned92 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','top_approval','previous_delivery'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    prev=json.loads(Path(c['previous_delivery']).read_text())
    for p,digest in prev['sources'].items():assert sha(p)==digest
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='seals92_buffers');outputs=[]
    for row in c['before91_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original
        material=next(i for i,m in enumerate(old['materials']) if m['name']=='primary_entrance_brown_leaf')
        for box in c['boxes']:
            name='primary_door92_'+box['id'];blob=helper['add_mesh'](doc,blob,name,solid(box['min'],box['max']),material)
            doc['nodes'][-1]['extras']={'scope':c['scope'],'solid_bounds':[box['min'],box['max']]}
        doc['nodes'][0]['extras']['door_closure92']={'boxes':c['boxes'],'added_triangles':84,'scope':c['scope']}
        doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob;outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('SEALS92_MODEL',p,sha(p),flush=True)
    for row in c['before91_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
