"""Independent inward-depth, full-document preservation and sampled clearance17."""
from pathlib import Path
import argparse,copy,importlib.util,json
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
s=importlib.util.spec_from_file_location('inner17_independent_helpers',ROOT/'ferramentas/soviet_housing/balcony_window_types16/test_windows.py');assert s and s.loader
t=importlib.util.module_from_spec(s);s.loader.exec_module(t);q=t.q

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path);p.add_argument('--baseline',action='store_true');args=p.parse_args()
    c=json.loads((UNIT/'claim.json').read_text());spec=json.loads((UNIT/'contract.json').read_text());source,original=q.read(c['source_variant'])
    path=Path(c['source_variant']) if args.baseline else args.model
    d,b,groups,tris,images=q.resource_check(path);worlds,parents=t.graph(d);names={n['name']:i for i,n in enumerate(d['nodes'])};moving=[names[n] for n in spec['moving_nodes']]
    fixed_bounds=[t.body(d,b,worlds,names[n]) for n in ['Win16FixedLeft','Win16FixedRight']]
    leaves=[t.body(d,b,worlds,i) for i in moving]
    inside=all(hi[2]<min(v[0][2] for v in fixed_bounds) for lo,hi,pane in leaves)
    print('INNER17_DEPTH_METRIC',json.dumps({'moving_z':[[float(lo[2]),float(hi[2])] for lo,hi,_ in leaves],'fixed_z':[[float(lo[2]),float(hi[2])] for lo,hi,_ in fixed_bounds],'inside':inside,'baseline':args.baseline}))
    assert inside,'Sliding leaves remain outside rather than inside the fixed side leaves'
    if args.baseline:raise AssertionError('Baseline unexpectedly already repaired')
    assert b[:len(original)]==original
    expected=copy.deepcopy(d)
    changed_names=spec['moving_nodes']+spec['track_nodes']
    for name in changed_names:
        i=names[name];assert d['nodes'][i]['translation']==[0,0,-.120]
        node=copy.deepcopy(d['nodes'][i]);node.pop('translation');assert node==source['nodes'][i]
        expected['nodes'][i]=copy.deepcopy(source['nodes'][i])
    assert len(d['accessors'])==len(source['accessors'])+2 and len(d['bufferViews'])==len(source['bufferViews'])+2
    for index,sampler in enumerate(d['animations'][0]['samplers']):
        a=q.values(d,b,sampler['output']);assert np.allclose(a[:,2],[-.120,-.120],atol=1e-8,rtol=0)
        old=q.values(source,original,source['animations'][0]['samplers'][index]['output']);assert np.array_equal(a[:,:2],old[:,:2])
        expected['animations'][0]['samplers'][index]['output']=source['animations'][0]['samplers'][index]['output']
    expected['accessors']=expected['accessors'][:len(source['accessors'])];expected['bufferViews']=expected['bufferViews'][:len(source['bufferViews'])];expected['buffers'][0]['byteLength']=source['buffers'][0]['byteLength']
    assert expected==source,'Unexpected JSON/resource/geometry change'
    for lo,hi,_ in leaves:assert np.allclose([lo[2],hi[2]],spec['expected_moving_z'],atol=2e-6,rtol=0)
    moving_desc=set().union(*(t.descendants(d,i) for i in moving));fixed=[]
    for i in worlds:
        if i in moving_desc or 'mesh' not in d['nodes'][i]:continue
        xyz=t.xyz(d,b,i,worlds[i]);fixed.append((d['nodes'][i]['name'],xyz.min(0),xyz.max(0)))
    queries=0
    for progress in np.linspace(0,1,spec['poses']):
        boxes=[]
        for j,(lo,hi,pane) in enumerate(leaves):
            center=(lo+hi)*.5+np.array([spec['lateral_course'][j]*progress,0,0]);half=(hi-lo)*.5;boxes.append((center,half))
            for label,a,z in fixed:
                assert t.separated(center,half,np.eye(3),a,z),(progress,j,label);queries+=1
        a,ah=boxes[0];v,vh=boxes[1];assert t.separated(v-a,vh,np.eye(3),-ah,ah);queries+=1
    assert not t.separated(np.zeros(3),np.ones(3),np.eye(3),-np.ones(3),np.ones(3))
    for p,h in c['protected'].items():assert q.sha(p)==h,p
    print('INNER17_RESOURCE_GREEN',json.dumps({'sha256':q.sha(path),'triangles':len(tris),'decoded_images':len(images),'poses':spec['poses'],'queries':queries,'meshes_materials_maps_and_unrelated_JSON_exact':True,'source_binary_prefix_exact':True,'four_rest_translations_two_clip_outputs_only':True,'finite_checks_not_safety_certification':True}))
if __name__=='__main__':main()
