"""Doorframe88: existing primary jamb/lintel triangles get existing brown finish.
No geometry/material-field/image modification; photographic colour is not a metal identification.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-frame88'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('FRAME88_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned88 output required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('top_approval','reference','previous_delivery'):assert sha(claim[key])==claim[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    previous=json.loads(Path(claim['previous_delivery']).read_text())
    for path,digest in previous['sources'].items():assert sha(path)==digest
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='frame88_buffer_helpers')
    payloads=[]
    for row in claim['before87_models']:
        assert sha(row['path'])==row['sha256'];before,original=helper['read'](row['path']);doc=copy.deepcopy(before);blob=original
        brown=next(i for i,m in enumerate(doc['materials']) if m['name']=='primary_entrance_brown_leaf')
        additions=[];count=0
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                if doc['materials'][primitive['material']]['name']!='galvanized_steel':continue
                ids=helper['get'](before,original,primitive['indices']).reshape(-1,3)
                positions=helper['get'](before,original,primitive['attributes']['POSITION']);tri=positions[ids];selected=np.zeros(len(ids),dtype=bool)
                for lower,upper in claim['boxes_xyz']:selected|=((tri>=np.asarray(lower))&(tri<=np.asarray(upper))).all(axis=(1,2))
                if not selected.any():continue
                assert not selected.all(),'Would leave empty source primitive'
                count+=int(selected.sum());part=copy.deepcopy(primitive);part['material']=brown
                part['indices'],blob=helper['append'](doc,blob,ids[selected].ravel(),'SCALAR','<u4',34963)
                primitive['indices'],blob=helper['append'](doc,blob,ids[~selected].ravel(),'SCALAR','<u4',34963)
                additions.append(part)
        assert count==84 and len(additions)==1
        mesh=len(doc['meshes']);doc['meshes'].append({'name':'primary_door_frame88','primitives':additions})
        node=len(doc['nodes']);doc['nodes'].append({'name':'primary_door_frame88','mesh':mesh});doc['nodes'][0]['children'].append(node)
        doc['nodes'][0]['extras']['doorframe_assignment88']={'triangles':84,'from':'galvanized_steel','to':'primary_entrance_brown_leaf','scope':claim['scope'],'historical_component_material_labels':'Original components describe older assignment; current primitive materials authoritative.'}
        doc['buffers'][0]['byteLength']=len(blob)
        text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
        payloads.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in payloads:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('FRAME88_MODEL',p,sha(p),flush=True)
    for row in claim['before87_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
