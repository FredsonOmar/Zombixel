"""Independent lower-frame contact and scoped preservation18, not builder metadata."""
from pathlib import Path
import argparse,importlib.util,json
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
s=importlib.util.spec_from_file_location('panels18_independent',ROOT/'ferramentas/soviet_housing/balcony_window_types16/test_windows.py');assert s and s.loader
t=importlib.util.module_from_spec(s);s.loader.exec_module(t);q=t.q
def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',action='store_true');p.add_argument('--model',type=Path);args=p.parse_args();c=json.loads((UNIT/'claim.json').read_text())
    path=Path(c['source_variant']) if args.baseline else args.model
    d,b,groups,tris,images=q.resource_check(path);worlds,_=t.graph(d);names={d['nodes'][i]['name']:i for i in worlds}
    if args.baseline:
        assert 'panels18_front_board_0' not in names
        print('EXPECTED_RED18: white panel and missing lower-jamb continuation');raise SystemExit(1)
    old,original=q.read(c['source_variant']);oldworld,_=t.graph(old);removed={i for i in oldworld if old['nodes'][i]['name'] in ['lower_front','lower_side_-1','lower_side_1']};assert len(removed)==3
    for key in ['nodes','meshes','materials','images','textures','accessors','bufferViews']:assert d[key][:len(old[key])]==old[key],key
    assert b[:len(original)]==original and d['animations']==old['animations']
    assert set(oldworld)&set(worlds)==set(oldworld)-removed
    added={i for i in worlds if i>=len(old['nodes'])};assert len(added)==16
    expected={}
    for side in [-1,1]:
        x0,x1=(1.068,1.132) if side==1 else (-1.132,-1.068)
        expected['panels18_front_post_'+str(side)]=([x0,.18,5.29],[x1,.85,5.35])
        expected['panels18_wall_post_'+str(side)]=([x0,.18,4.51],[x1,.85,4.56])
        expected['panels18_side_bottom_'+str(side)]=([x0,.18,4.56],[x1,.225,5.29])
    expected['panels18_front_bottom']=([-1.068,.18,5.29],[1.068,.225,5.35])
    for j in range(3):
        y0=.225+j*(.85-.225)/3;y1=.225+(j+1)*(.85-.225)/3
        expected['panels18_front_board_'+str(j)]=([-1.068,y0,5.30],[1.068,y1,5.33])
        for side in [-1,1]:
            lo,hi=(-1.112,-1.08) if side==-1 else (1.08,1.112)
            expected['panels18_side_'+str(side)+'_board_'+str(j)]=([lo,y0,4.56],[hi,y1,5.29])
    lowertris=[]
    for name,(lo,hi) in expected.items():
        i=names[name];xyz=t.xyz(d,b,i,worlds[i]);assert np.allclose(xyz.min(0),lo,atol=4e-7,rtol=0);assert np.allclose(xyz.max(0),hi,atol=4e-7,rtol=0)
        n=d['nodes'][i]
        for prim in d['meshes'][n['mesh']]['primitives']:
            ix=q.values(d,b,prim['indices']).reshape(-1).astype(int);a=q.values(d,b,prim['attributes']['POSITION']);lowertris.extend(a[ix].reshape(-1,3,3))
    lowertris=np.asarray(lowertris)
    # Complete lower coverage including the two discrete board seams, not paint over gaps.
    rays=0
    for x in np.linspace(-1.125,1.125,23):
        for y in [.181,.224,.226,.432333333,.433333333,.434333333,.640666667,.641666667,.642666667,.849]:
            hit=q.z_hit(lowertris,float(x),y,'front');assert hit is not None and 5.29<=hit<=5.351,(x,y,hit);rays+=1
    # End faces sit under existing jambs, not floating beyond their ends.
    for side,jamb in [(-1,'front_mullion_0'),(1,'front_mullion_3')]:
        new=t.xyz(d,b,names['panels18_front_post_'+str(side)],worlds[names['panels18_front_post_'+str(side)]])
        prior=t.xyz(old,original,next(i for i in oldworld if old['nodes'][i]['name']==jamb),np.zeros(3))
        assert np.array_equal(new.max(0)[[1]],prior.min(0)[[1]])
        assert np.array_equal(new.min(0)[[0,2]],prior.min(0)[[0,2]]) and np.array_equal(new.max(0)[[0,2]],prior.max(0)[[0,2]])
    # New geometry never reaches the lower moving-leaf Y datum .906.
    assert lowertris[:,:,1].max()<.906
    for p,h in c['protected'].items():assert q.sha(p)==h,p
    print('PANELS18_RESOURCE_GREEN',json.dumps({'sha256':q.sha(path),'new_parts':16,'horizontal_boards':9,'connecting_frame_parts':7,'front_coverage_rays':rays,'unchanged_upper_nodes':len(oldworld)-3,'upper_animations_and_meshes_exact':True,'corner_post_contact_exact':True,'triangles':len(tris),'decoded_images':len(images),'human_approval':False}))
if __name__=='__main__':main()
