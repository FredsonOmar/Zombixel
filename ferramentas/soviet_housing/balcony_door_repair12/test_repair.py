"""Independent acceptance for the three specific door12 complaints."""
from pathlib import Path
import argparse,importlib.util,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-door-repair12'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
t=load('repair12_independent_geometry',ROOT/'ferramentas/soviet_housing/balcony_access_doors10/test_doors.py')
separated=load('repair12_independent_sat',ROOT/'ferramentas/soviet_housing/balcony_access_doors10/test_clearance.py').separated

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path);parser.add_argument('--baseline',action='store_true');args=parser.parse_args()
    claim=json.loads((UNIT/'claim.json').read_text());path=Path(claim['source_model']) if args.baseline else args.model
    d,b,groups,tris,images=t.q.resource_check(path);a=t.active(d);source,original=t.q.read(claim['source_model']);old=t.active(source)
    missing=0;rays=0;queries=0
    for f in range(1,5):
        floor=.55+f*2.7+.18
        for side,cx in [('left',-8.),('right',8.)]:
            prefix='BalconyDoorPhoto11' if args.baseline else 'BalconyDoorRepair12'
            ni=next(i for i in a if d['nodes'][i]['name']==f'{prefix}_{f}_{side}');pivot=a[ni]
            assert np.allclose(pivot,[cx+.335,floor,4.23],atol=1e-6)
            near=[]
            for i in a:
                node=d['nodes'][i];name=node.get('name','')
                if 'mesh' not in node:continue
                if name.startswith((f'balcony_door11_{f}_{side}',f'balcony_door12_{f}_{side}')):near.append(t.triangles(d,b,node,a[i]))
            nearby=np.concatenate(near)
            # Closed perimeter and its four corners, not only leaf centers.
            for dx in [-.425,-.419,-.37,-.360,-.352,0.,.347,.355,.370,.419,.425]:
                for dy in [.006,.020,.14,.40,.9,1.5,1.919,1.925,1.94,1.975]:
                    hit=t.q.z_hit(nearby,cx+dx,floor+dy,'front');rays+=1
                    if hit is None or not 4.16<hit<4.55:missing+=1
            if args.baseline:continue
            # Independent convex decomposition of the specified rebated profile,
            # used as a conservative collision envelope for sampled swing.
            def block(x0,y0,z0,x1,y1,z1):return (np.array([cx+x0,floor+y0,z0]),np.array([cx+x1,floor+y1,z1]))
            fixed=[block(-.42,0,4.17,-.365,1.98,4.53),block(-.365,0,4.258,-.345,1.98,4.53),block(.365,0,4.17,.42,1.98,4.53),block(.335,0,4.258,.365,1.98,4.53),block(-.365,1.93,4.17,.365,1.98,4.53),block(-.365,1.91,4.258,.365,1.93,4.53),block(-.365,-.018,4.17,.365,.003,4.53),block(-.365,.003,4.258,.365,.025,4.53)]
            for child in d['nodes'][ni]['children']:
                xyz=t.triangles(d,b,d['nodes'][child],np.zeros(3)).reshape(-1,3);lo,hi=xyz.min(0),xyz.max(0);center=(lo+hi)*.5;half=(hi-lo)*.5
                for angle in np.linspace(0,-math.pi*.5,91):
                    c,s=math.cos(angle),math.sin(angle);rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
                    for lower,upper in fixed:
                        assert separated(pivot+rotation@center,half,rotation,lower,upper),(d['nodes'][child]['name'],float(angle),lower.tolist(),upper.tolist());queries+=1
    used={p['material'] for i in a if 'mesh' in d['nodes'][i] for p in d['meshes'][d['nodes'][i]['mesh']]['primitives']}
    paints=[d['materials'][i] for i in used if d['materials'][i]['name']=='door12_painted_wood']
    glasses=[d['materials'][i] for i in used if d['materials'][i]['name'] in ['door12_clear_glass','door11_neutral_glazing_approximation']]
    assert len(glasses)==1
    glass=glasses[0];factor=glass['pbrMetallicRoughness']['baseColorFactor']
    wood_ok=len(paints)==1 and 'normalTexture' in paints[0] and 'metallicRoughnessTexture' in paints[0]['pbrMetallicRoughness']
    clear_ok=glass['alphaMode']=='BLEND' and factor[3]<=.03 and min(factor[:3])>=.95
    if args.baseline:
        failures={'open_perimeter_samples':missing,'painted_wood_pbr_missing':not wood_ok,'clear_glass_missing':not clear_ok};print('EXPECTED_RED_DOOR12',json.dumps(failures));assert missing>0 and not wood_ok and not clear_ok;raise SystemExit(1)
    assert missing==0,('unclosed perimeter samples',missing)
    assert wood_ok and clear_ok
    for key in ['nodes','meshes','materials','accessors','bufferViews']:
        assert d[key][:len(source[key])]==source[key],key
    assert b[:len(original)]==original
    assert d['images'][:len(source['images'])]==source['images']
    for i in old:
        name=source['nodes'][i].get('name','')
        changed=name.startswith('BalconyDoorPhoto11_') or (name.startswith('balcony_door11_') and ('_frame_' in name or '_leaf_' in name))
        if changed:assert i not in a,name
        else:assert i in a and np.array_equal(a[i],old[i]),name
    assert not separated(np.zeros(3),np.ones(3),np.eye(3),-np.ones(3),np.ones(3))
    for p,h in claim['protected'].items():assert t.q.sha(p)==h,p
    print('DOOR12_RESOURCE_GREEN',json.dumps({'doors':8,'triangles':len(tris),'perimeter_samples':rays,'missing':missing,'sampled_clearance_queries':queries,'poses_per_door':91,'painted_wood_pbr':wood_ok,'clear_glass':clear_ok,'unrelated_preserved':True,'source_resource_prefix_exact':True,'limits':'Finite perimeter and conservative rebated-profile swing samples, not campaign collision or safety certification.'}))
if __name__=='__main__':main()
