"""Independent exported-geometry checks for the reference-led facade revision."""
from pathlib import Path
import hashlib
import io
import json
import sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'


def nodes(a):
    def visit(index,parent):
        n=a.doc['nodes'][index]
        if 'matrix' in n:local=np.array(n['matrix']).reshape(4,4).T
        else:
            x,y,z,w=n.get('rotation',(0,0,0,1))
            r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                        [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                        [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
            local=np.eye(4);local[:3,:3]=r@np.diag(n.get('scale',(1,1,1)));local[:3,3]=n.get('translation',(0,0,0))
        transform=parent@local
        if 'mesh' in n:
            for p in a.doc['meshes'][n['mesh']]['primitives']:
                yield p,transform
        for c in n.get('children',[]):yield from visit(c,transform)
    scene=a.doc['scenes'][a.doc.get('scene',0)]
    for n in scene['nodes']:yield from visit(n,np.eye(4))


def inspect(path):
    a=Audit(path);report=a.run()
    if report['errors']:raise ValueError(report['errors'])
    panes=[];points=[];uv_errors=[];frames=[]
    for p,t in nodes(a):
        pos=np.asarray(a.accessor(p['attributes']['POSITION'])[1])
        world=(np.c_[pos,np.ones(len(pos))]@t.T)[:,:3];points.extend(world.tolist())
        material=a.doc['materials'][p['material']]['name']
        if 'TANGENT' in p['attributes']:
            tang=np.asarray(a.accessor(p['attributes']['TANGENT'])[1]);norm=np.asarray(a.accessor(p['attributes']['NORMAL'])[1])
            frames.append(bool(np.max(abs(np.linalg.norm(tang[:,:3],axis=1)-1))<.003 and np.max(abs(np.einsum('ij,ij->i',tang[:,:3],norm)))<.003 and np.max(abs(abs(tang[:,3])-1))<.001))
        if 'terracotta' in material.lower() and 'TEXCOORD_0' in p['attributes']:
            uv=np.asarray(a.accessor(p['attributes']['TEXCOORD_0'])[1]);n=np.asarray(a.accessor(p['attributes']['NORMAL'])[1])
            selected=n[:,2]>.98
            if selected.any():
                expected=np.c_[(world[selected,0]+6.5)/13,1-world[selected,1]/6]
                uv_errors.append(float(np.max(abs(expected-uv[selected]))))
        if 'glaz' not in material.lower() and 'glass' not in material.lower():continue
        ids=np.asarray(a.accessor(p['indices'])[1],dtype=int).ravel()
        parent=list(range(len(pos)));key={}
        def find(x):
            while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
            return x
        def join(x,y):parent[find(x)]=find(y)
        for i,v in enumerate(world):
            k=tuple(np.round(v,5))
            if k in key:join(i,key[k])
            else:key[k]=i
        for i in range(0,len(ids),3):join(int(ids[i]),int(ids[i+1]));join(int(ids[i]),int(ids[i+2]))
        groups={}
        for i in range(len(pos)):groups.setdefault(find(i),[]).append(i)
        for inds in groups.values():
            lo=world[inds].min(axis=0);hi=world[inds].max(axis=0)
            if lo[0]>-.65 and lo[2]>3.0 and hi[0]-lo[0]>1.0 and hi[1]-lo[1]>1.8:
                panes.append({'min':lo.tolist(),'max':hi.tolist(),'width':float(hi[0]-lo[0])})
    decoded=0
    for image in a.doc.get('images',[]):
        if 'bufferView' not in image:raise ValueError('Nonembedded material image')
        data,_,_=a.view(image['bufferView'])
        with Image.open(io.BytesIO(data)) as img:img.load()
        decoded+=1
    values=np.asarray(points)
    return {'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'images_decoded':decoded,'window_components':sorted(panes,key=lambda x:x['min'][0]),'bounds':[values.min(axis=0).tolist(),values.max(axis=0).tolist()],'uv_world_max_error':max(uv_errors,default=None),'tangent_frames_valid':bool(frames) and all(frames),'statistics':report['statistics']}


def equal_windows(r):
    widths=[p['width'] for p in r['window_components']]
    return len(widths)==3 and max(widths)-min(widths)<.002


def main():
    dest=BASE/'focused-validation-final.json'
    if dest.exists():raise FileExistsError(dest)
    before=inspect(ROOT/'assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb')
    failed_uv=inspect(BASE/'model-r1/soviet_grocery_store_v3.glb')
    after=inspect(BASE/'model-r3/soviet_grocery_store_v3.glb')
    checks={
        'baseline_rejected_by_equal_window_test':not equal_windows(before),
        'candidate_three_equal_window_widths':equal_windows(after),
        'candidate_roof_below_4_45m':after['bounds'][1][1]<4.45,
        'previous_roof_above_5m':before['bounds'][1][1]>5,
        'UV_regression_r1_is_RED':failed_uv['uv_world_max_error'] is not None and failed_uv['uv_world_max_error']>.05,
        'UV_candidate_final_is_GREEN':after['uv_world_max_error'] is not None and after['uv_world_max_error']<.00001,
        'candidate_all_embedded_maps_decoded':after['images_decoded']==10,
        'candidate_exported_tangent_frames_valid':after['tangent_frames_valid'],
        'canonical_unchanged':before['sha256']=='883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8',
        'reference_unchanged':hashlib.sha256((ROOT/'references/soviet-grocery-store/user-reference.png').read_bytes()).hexdigest()=='a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416',
    }
    result={'checks':checks,'baseline':before,'failed_uv_attempt':failed_uv,'candidate':after,'all_passed':all(checks.values())}
    dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))
    if not result['all_passed']:raise SystemExit(1)

if __name__=='__main__':main()
