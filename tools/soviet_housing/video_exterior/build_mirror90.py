"""User correction90: left door is unscaled horizontal mirror of right89.
Reuse shell/inset/pull, same YZ/materials. No photograph-left recess reconstruction.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/mirrored-door90'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('MIRROR90_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned90 output required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','top_approval','previous_delivery'):assert sha(claim[key])==claim[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    previous=json.loads(Path(claim['previous_delivery']).read_text())
    for p,h in previous['sources'].items():assert sha(p)==h
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='mirror90_buffer_helpers')
    reader=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='mirror90_accessor_helper')['accessor'];outputs=[]
    for row in claim['before89_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original;sources=[]
        for name in claim['source_mesh_names']:
            meshes=[m for m in old['meshes'] if m['name']==name];assert len(meshes)==1 and len(meshes[0]['primitives'])==1
            sources.append(meshes[0]['primitives'][0])
        pulls=[]
        for mesh in old['meshes']:
            for pr in mesh['primitives']:
                if old['materials'][pr['material']]['name']!='galvanized_steel':continue
                ix=reader(old,original,pr['indices']).reshape(-1,3);ps=reader(old,original,pr['attributes']['POSITION']);tri=ps[ix]
                mask=((tri[:,:,0]>7.4499)&(tri[:,:,0]<7.6101)&(tri[:,:,1]>1.38)&(tri[:,:,1]<1.42)&(tri[:,:,2]>4.29)&(tri[:,:,2]<4.38)).all(axis=1)
                if mask.any():assert mask.all() and len(ix)==28;pulls.append(pr)
        assert len(pulls)==1;sources.extend(pulls)
        assert [old['accessors'][p['indices']]['count']//3 for p in sources]==[26,18,28]
        mirrored=[]
        for pr in sources:
            ix=reader(old,original,pr['indices']).reshape(-1,3)[:,[0,2,1]].ravel();attrs={}
            for key,index in pr['attributes'].items():
                values=reader(old,original,index)[ix].astype(float).copy()
                if key=='POSITION':values[:,0]=2*claim['mirror_plane_x']-values[:,0]
                elif key=='NORMAL':values[:,0]*=-1
                elif key=='TANGENT':values[:,0]*=-1;values[:,3]*=-1
                attrs[key],blob=helper['append'](doc,blob,values,old['accessors'][index]['type'])
            indices,blob=helper['append'](doc,blob,np.arange(len(ix),dtype='<u4'),'SCALAR','<u4',34963)
            p=copy.deepcopy(pr);p['attributes']=attrs;p['indices']=indices;mirrored.append(p)
        targets=[i for i,m in enumerate(old['meshes']) if m['name']==claim['replace_mesh_name']];assert len(targets)==1;mi=targets[0]
        assert sum(old['accessors'][p['indices']]['count']//3 for p in old['meshes'][mi]['primitives'])==28
        doc['meshes'][mi]={'name':'primary_left_mirrored_door90','primitives':mirrored}
        nodes=[n for n in doc['nodes'] if n.get('mesh')==mi];assert len(nodes)==1;node=nodes[0]
        historical=copy.deepcopy(node.get('extras',{}));node['name']='primary_left_mirrored_door90';node['extras']={'scope':claim['scope'],'superseded87_node_metadata':historical}
        doc['nodes'][0]['extras']['door_mirror90']={'user_correction':claim['user_correction'],'mirror_plane_x':claim['mirror_plane_x'],'replaced_left87_triangles':28,'mirrored_right_triangles':72,'scope':claim['scope'],'supersedes':'second_leaf87 recess/width interpretation; photograph-left no longer reconstruction target. Right89 unchanged.'}
        doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob;outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('MIRROR90_MODEL',p,sha(p),flush=True)
    for row in claim['before89_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
