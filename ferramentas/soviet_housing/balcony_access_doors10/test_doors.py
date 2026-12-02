"""Parent acceptance: resources, selective preservation, doorway coverage and exported animation."""
from pathlib import Path
import argparse
import importlib.util
import json
import re
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-access-doors10'
spec=importlib.util.spec_from_file_location('access10_independent_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)


def active(doc):
    result={}
    def visit(i,offset):
        node=doc['nodes'][i];offset=offset+np.array(node.get('translation',[0,0,0]))
        assert i not in result;result[i]=offset
        for child in node.get('children',[]):visit(child,offset)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,np.zeros(3))
    return result


def triangles(doc,blob,node,offset):
    return np.concatenate([q.values(doc,blob,p['attributes']['POSITION'])[q.values(doc,blob,p['indices']).astype(int).reshape(-1)].reshape(-1,3,3)+offset for p in doc['meshes'][node['mesh']]['primitives']])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path);parser.add_argument('--baseline',action='store_true');args=parser.parse_args()
    claim=json.loads((UNIT/'claim.json').read_text());source=Path(claim['source_model'])
    path=source if args.baseline else args.model
    d,b,groups,tri,images=q.resource_check(path);a=active(d)
    hinges={d['nodes'][i]['name']:i for i in a if re.fullmatch(r'BalconyDoor_[1-4]_(left|right)',d['nodes'][i].get('name',''))}
    if args.baseline:
        assert len(hinges)!=8
        print('EXPECTED_RED_BALCONY_ACCESS_DOORS: predecessor lacks8 opening access doors')
        raise SystemExit(1)
    assert len(hinges)==8,hinges
    old,original=q.read(source);old_a=active(old)
    replace=lambda name:bool(re.fullmatch(r'wall_front_[1-4]_sill_[15]',name))
    remove=lambda name:bool(re.match(r'window_[1-4]_(left|right)_6_',name))
    removed=[i for i in old_a if remove(old['nodes'][i]['name'])]
    assert len(removed)==96
    assert not (set(removed)&set(a)), 'old window/sill geometry still active'
    for i in old_a:
        if i in removed or replace(old['nodes'][i]['name']):continue
        assert i in a and d['nodes'][i]==old['nodes'][i],old['nodes'][i]['name']
        assert np.array_equal(a[i],old_a[i])
    assert d['meshes'][:len(old['meshes'])]==old['meshes']
    assert d['materials'][:len(old['materials'])]==old['materials']
    assert b[:len(original)]==original
    assert d.get('images')==old.get('images')
    rays=0
    for f in range(1,5):
        base=.55+2.7*f
        for side,cx,column in [('left',-8.,1),('right',8.,5)]:
            name=f'balcony_door_{f}_{side}_lower_wall'
            ni=next(i for i in a if d['nodes'][i]['name']==name)
            wall=triangles(d,b,d['nodes'][ni],a[ni]);assert abs(wall[:,:,1].max()-(base+.18))<3e-5
            hi=hinges[f'BalconyDoor_{f}_{side}'];hinge=d['nodes'][hi]
            assert abs(a[hi][1]-(base+.18))<3e-5
            assert abs(a[hi][0]-(cx-.48))<3e-5
            moving=[]
            def collect(i):
                n=d['nodes'][i]
                if 'mesh' in n:moving.append(triangles(d,b,n,a[i]))
                for child in n.get('children',[]):collect(child)
            collect(hi);assert moving
            leaf=np.concatenate(moving)
            # Sample at lower/mid/upper panel; a short segment across facade must be covered closed.
            for dx in [-.30,0.,.30]:
                for dy in [.25,.55,1.1,1.65]:
                    hit=q.z_hit(leaf,cx+dx,base+.18+dy,'front')
                    assert hit is not None and 4.10<hit<4.5,(f,side,dx,dy,hit)
                    rays+=1
            # Mathematical endpoint at+90deg:Y rotation sends leaf into negative Z.
            local=leaf-a[hi];rotated=local[:,:,[2,1,0]].copy();rotated[:,:,2]*=-1;rotated+=a[hi]
            assert rotated[:,:,2].min()<3.5 and rotated[:,:,0].max()<cx-.35
    animation=next(v for v in d.get('animations',[]) if v['name']=='BalconyDoorsOpen')
    channels=animation['channels'];assert len(channels)==8
    assert {v['target']['node'] for v in channels}==set(hinges.values())
    for channel in channels:
        assert channel['target']['path']=='rotation'
        sampler=animation['samplers'][channel['sampler']]
        times=q.values(d,b,sampler['input']).reshape(-1);rot=q.values(d,b,sampler['output'])
        assert times[0]==0 and times[-1]==1 and np.all(np.diff(times)>0)
        assert np.allclose(rot[0],[0,0,0,1],atol=1e-7)
        assert np.allclose(rot[-1],[0,np.sqrt(.5),0,np.sqrt(.5)],atol=1e-7)
    for p,h in claim['protected'].items():assert q.sha(p)==h,p
    print('BALCONY_ACCESS_RESOURCE_GREEN',json.dumps({'doors':8,'removed_window_parts':96,'lowered_wall_spans':8,'coverage_samples':rays,'triangles':len(tri),'protected_files':len(claim['protected']),'animation_channels':8,'sha256':q.sha(path)}))


if __name__=='__main__':main()
