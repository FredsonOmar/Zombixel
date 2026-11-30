"""Existing entrance paint84; exact83 payloads retained.
No door pose, top79 or geometry changes. Selected overlays include hidden faces.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/left-pier84'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('PIER84_OUT',str(OUT/'candidate-complete'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned84 target required')
    claim=json.loads((OUT/'claim-refined84.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert sha(OUT/'claim.json')==claim['original_claim_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256'];assert sha(claim['top_approval'])==claim['top_approval_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='pier84_buffer_helpers')
    payloads=[]
    for row in claim['before83_models']:
        assert sha(row['path'])==row['sha256'];before,original=helper['read'](row['path']);doc=copy.deepcopy(before);blob=original
        sources={i:m['name'] for i,m in enumerate(doc['materials']) if m['name'] in ('exposed_aggregate_facade','primary_front_faded_rose_plinth','primary_horizontal_panel_sealant')}
        paint=next(i for i,m in enumerate(doc['materials']) if m['name']=='primary_headwall_bluegreen61')
        destination=[m for m in doc['meshes'] if any(p['material']==paint for p in m['primitives'])];assert len(destination)==1
        counts={name:0 for name in sources.values()};selected_primitives=[]
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                if primitive['material'] not in sources:continue
                idx=helper['get'](before,original,primitive['indices']).reshape(-1,3)
                positions=helper['get'](before,original,primitive['attributes']['POSITION']);tri=positions[idx]
                role=sources[primitive['material']]
                if role=='exposed_aggregate_facade':
                    selected=((tri[:,:,0]>=5.99999)&(tri[:,:,0]<=6.72501)&(tri[:,:,1]>=.54999)&(tri[:,:,1]<=3.25001)&(abs(tri[:,:,2]-4.5)<1e-6)).all(axis=1)
                else:
                    side=((tri[:,:,0]>=5.9999)&(tri[:,:,0]<=6.7101)).all(axis=1)|((tri[:,:,0]>=8.2899)&(tri[:,:,0]<=9.0001)).all(axis=1)
                    selected=side&((tri[:,:,1]>=.5499)&(tri[:,:,1]<=1.8701)&(tri[:,:,2]>=4.505)&(tri[:,:,2]<=4.5501)).all(axis=1)
                if not selected.any():continue
                counts[role]+=int(selected.sum())
                selected_primitive=copy.deepcopy(primitive);selected_primitive['material']=paint
                selected_primitive['indices'],blob=helper['append'](doc,blob,idx[selected].ravel(),'SCALAR','<u4',34963)
                primitive['indices'],blob=helper['append'](doc,blob,idx[~selected].ravel(),'SCALAR','<u4',34963)
                selected_primitives.append(selected_primitive)
        assert counts=={'exposed_aggregate_facade':2,'primary_front_faded_rose_plinth':60,'primary_horizontal_panel_sealant':60}
        assert len(selected_primitives)==3
        destination[0]['primitives'].extend(selected_primitives)
        doc['nodes'][0]['extras']['paint_assignment84']={'source_roles':counts,'destination_role':'primary_headwall_bluegreen61','added_triangles':122,'current_destination_triangles':126,'scope':'Left wall front plus2lower entrance-side overlays and their caps; outside pink plinth/door/top79 preserved. Entire overlay/cap faces assigned including hidden backs/edges; authorial continuation, not recovered hidden appearance. Old maps no longer consumed by selected triangles; payloads retained for other users. Old material scope extras are historical; no geometry/UV/material field changes.'}
        doc['buffers'][0]['byteLength']=len(blob)
        text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
        payloads.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in payloads:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('PIER84_MODEL',p,sha(p),flush=True)
    for row in claim['before83_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
