"""Parent-only independent preservation, motion and finite sweep checks for16."""
from pathlib import Path
import argparse,importlib.util,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);assert s and s.loader
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=load('win16_independent_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
separated=load('win16_independent_sat',ROOT/'ferramentas/soviet_housing/balcony_access_doors10/test_clearance.py').separated

def graph(d):
    result={};parent={};pending=[(i,np.zeros(3),None) for i in d['scenes'][d.get('scene',0)]['nodes']]
    while pending:
        i,t,up=pending.pop();assert i not in result
        n=d['nodes'][i];assert not any(k in n for k in ['rotation','matrix','scale'])
        t=t+np.asarray(n.get('translation',[0,0,0]),float);result[i]=t;parent[i]=up
        pending.extend((ci,t,i) for ci in n.get('children',[]))
    return result,parent

def descendants(d,i):
    result={i}
    for child in d['nodes'][i].get('children',[]):result|=descendants(d,child)
    return result

def xyz(d,b,i,t):
    return np.concatenate([q.values(d,b,p['attributes']['POSITION']) for p in d['meshes'][d['nodes'][i]['mesh']]['primitives']]).astype(float)+t

def body(d,b,worlds,i):
    wood={j for j,m in enumerate(d['materials']) if m['name'] in ['coherent15_painted_wood','coherent15_painted_wood_small_bevel']}
    arrays=[];panes=[]
    for ci in descendants(d,i):
        n=d['nodes'][ci]
        if 'mesh' not in n:continue
        for p in d['meshes'][n['mesh']]['primitives']:
            role=d['materials'][p['material']]['name'];a=q.values(d,b,p['attributes']['POSITION']).astype(float)+worlds[ci]
            if p['material'] in wood:arrays.append(a)
            if role=='glass_blue_gray':panes.append(a)
    assert arrays and len(panes)==1,(d['nodes'][i]['name'],len(panes))
    a=np.concatenate(arrays);return a.min(0),a.max(0),panes[0]

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path,nargs='?');p.add_argument('--baseline',action='store_true');args=p.parse_args()
    claim=json.loads((UNIT/'claim.json').read_text());contract=json.loads((UNIT/'contract.json').read_text());source,original=q.read(claim['source_variant']);old_world,_=graph(source)
    if args.baseline:
        names={n['name'] for n in source['nodes']};assert 'Win16SlideLeft' not in names and 'Win16OutLeft' not in names
        print('EXPECTED_RED16: no four-leaf sliding or two-leaf outward variant/clip');raise SystemExit(1)
    results={}
    removed={i for i in old_world if source['nodes'][i]['name'].startswith(('front_glass_','sash_')) or source['nodes'][i]['name'] in ['front_mullion_1','front_mullion_2']}
    assert len(removed)==11
    for asset,kind in [('glazed_slide4','slider'),('glazed_outward2','outward')]:
        path=args.directory/(asset+'.glb');d,b,groups,tris,images=q.resource_check(path);worlds,parents=graph(d);spec=contract[kind]
        assert b[:len(original)]==original
        for key in ['nodes','meshes','materials','images','textures','bufferViews','accessors']:
            assert d.get(key,[])[:len(source.get(key,[]))]==source.get(key,[]),key
        assert set(old_world)&set(worlds)==set(old_world)-removed
        names={d['nodes'][i]['name']:i for i in worlds};assert len(names)==len(worlds),'globally unique active names'
        moving=[names[name] for name in spec['moving_nodes']];moving_desc=set().union(*(descendants(d,i) for i in moving))
        targets=[]
        for j,i in enumerate(moving):
            lo,hi,pane=body(d,b,worlds,i)
            expected_x=spec['moving'][j] if kind=='slider' else spec['leaf_x'][j]
            expected_z=spec['moving_z'] if kind=='slider' else spec['leaf_z']
            assert np.allclose(lo,[expected_x[0],.906,expected_z[0]],atol=2e-6,rtol=0),(asset,'leaf low',lo)
            assert np.allclose(hi,[expected_x[1],2.494,expected_z[1]],atol=2e-6,rtol=0),(asset,'leaf high',hi)
            assert pane[:,0].min()>lo[0]+.02 and pane[:,0].max()<hi[0]-.02
            assert pane[:,1].min()>lo[1]+.02 and pane[:,1].max()<hi[1]-.02
            pivot=worlds[i];targets.append((lo,hi,pivot))
            expected_base=np.zeros(3) if kind=='slider' else np.asarray(spec['pivot'][j])
            assert np.allclose(pivot,expected_base,atol=2e-6,rtol=0)
        if kind=='slider':
            for j,name in enumerate(spec['fixed_nodes']):
                lo,hi,pane=body(d,b,worlds,names[name]);assert np.allclose(lo,[spec['fixed'][j][0],.906,spec['fixed_z'][0]],atol=2e-6,rtol=0);assert np.allclose(hi,[spec['fixed'][j][1],2.494,spec['fixed_z'][1]],atol=2e-6,rtol=0)
        assert len(d.get('animations',[]))==1
        clip=d['animations'][0];assert clip['name']==spec['clip'] and len(clip['channels'])==2
        for channel in clip['channels']:
            j=moving.index(channel['target']['node']);sampler=clip['samplers'][channel['sampler']]
            times=q.values(d,b,sampler['input']).reshape(-1);values=q.values(d,b,sampler['output']);assert np.array_equal(times,[0,1]) and sampler.get('interpolation','LINEAR')=='LINEAR'
            if kind=='slider':assert channel['target']['path']=='translation' and np.allclose(values,[[0,0,0],spec['translation'][j]],atol=2e-6,rtol=0)
            else:
                angle=spec['rotation_y'][j];assert channel['target']['path']=='rotation';assert np.allclose(values,[[0,0,0,1],[0,math.sin(angle/2),0,math.cos(angle/2)]],atol=2e-6,rtol=0)
        fixed=[]
        for i in worlds:
            if i in moving_desc or 'mesh' not in d['nodes'][i]:continue
            a=xyz(d,b,i,worlds[i]);fixed.append((d['nodes'][i]['name'],a.min(0),a.max(0)))
        queries=0
        for progress in np.linspace(0,1,contract['motion_poses']):
            boxes=[]
            for j,(lo,hi,pivot) in enumerate(targets):
                angle=0. if kind=='slider' else spec['rotation_y'][j]*progress;c,s=math.cos(angle),math.sin(angle);rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
                center=pivot+rotation@((lo+hi)*.5-pivot)
                if kind=='slider':center+=np.asarray(spec['translation'][j])*progress
                half=(hi-lo)*.5;boxes.append((center,half,rotation))
                for label,a,z in fixed:
                    assert separated(center,half,rotation,a,z),(asset,float(progress),spec['moving_nodes'][j],label)
                    queries+=1
            a,ah,ar=boxes[0];c,ch,cr=boxes[1]
            # Transform the second OBB into the first's frame for the independent SAT.
            assert separated(ar.T@(c-a),ch,ar.T@cr,-ah,ah),(asset,'leaf-leaf',float(progress));queries+=1
        results[asset]={'sha256':q.sha(path),'triangles':len(tris),'decoded_images':len(images),'retained_source_nodes':len(old_world)-len(removed),'removed_front_nodes':len(removed),'motion_poses':contract['motion_poses'],'sweep_queries':queries,'clip':clip['name']}
    assert not separated(np.zeros(3),np.ones(3),np.eye(3),-np.ones(3),np.ones(3))
    for path,h in claim['protected'].items():assert q.sha(path)==h,path
    print('WINDOW16_RESOURCE_GREEN',json.dumps({'models':results,'old5_and_shell_preserved':True,'finite_queries_not_safety_certification':True,'human_approval':False}))
if __name__=='__main__':main()
