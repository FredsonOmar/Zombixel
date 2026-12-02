"""Supplemental immutable-candidate design checks; artistic dimensions, not safety."""
from pathlib import Path
import argparse, hashlib, importlib.util, json
import numpy as np
T=Path(__file__).resolve().parent;R=T.parents[1];TOL=1e-5
HELPERS=['ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    spec=importlib.util.spec_from_file_location('pods_design_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
G=load(T/'test_geometry.py')
def check(parts):
    rows=[]
    for i,(x,h) in enumerate(zip([-1.6,-.8,0,.8,1.6],[.25,.4,.55,.4,.25]),1):
        z=-.25 if i%2 else .25
        for kind,low,high,radius in [('Pad',0,.06,.18),('Stem',.06,h-.08,.06),('Top',h-.08,h,.25)]:
            name=f'{kind}_{i:02d}';tri=parts[name];lo,hi=G.bounds(tri)
            assert np.allclose([lo[1],hi[1]],[low,high],atol=TOL,rtol=0),(name,'height')
            assert np.allclose((lo+hi)[[0,2]]/2,[x,z],atol=TOL,rtol=0),(name,'center')
            vertices=np.unique(np.round(tri.reshape(-1,3),7),axis=0)
            radii=np.linalg.norm(vertices[:,[0,2]]-[x,z],axis=1)
            assert np.allclose(radii,radius,atol=TOL,rtol=0),(name,'round radius')
            # Oriented closed edges, beyond the original unoriented edge count.
            edges={}
            for t in tri:
                v=[tuple(np.round(p,7)) for p in t]
                for a,b in zip(v,v[1:]+v[:1]):
                    key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+(1 if a<b else -1)
            assert all(v==0 for v in edges.values()),(name,'oriented edges')
            rows.append({'name':name,'top_y':float(hi[1]),'radius_m':radius,'center_xz':[x,z]})
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();result={'passed':False,'sha256':sha(a.model),'verification_script_sha256':sha(Path(__file__)),'dependency_hashes':{n:sha(R/n) for n in HELPERS}}
    try:
        audit=G.road.RoadAudit(a.model);resource=audit.run()
        assert not resource['errors'] and not resource['warnings']
        parts,dots=G.extract(audit);rows=check(parts)
        assert min(dots.values())>.9999,('normal agreement',min(dots.values()))
        controls=[]
        for name in ['Top_01','Top_02','Top_03','Top_04','Top_05']:
            for axis in [0,1,2]:
                changed=dict(parts);delta=np.zeros(3);delta[axis]=.02;changed[name]=parts[name]+delta
                try:check(changed)
                except AssertionError:controls.append([name,'translation',axis])
                else:raise AssertionError('wrong dimension accepted')
            changed=dict(parts);c=np.mean(G.bounds(parts[name]),axis=0);changed[name]=(parts[name]-c)*[1.1,1,1.1]+c
            try:check(changed)
            except AssertionError:controls.append([name,'wrong diameter'])
            else:raise AssertionError('wrong diameter accepted')
        rays=[]
        for i in range(1,6):
            name=f'Top_{i:02d}';lo,hi=G.bounds(parts[name]);c=(lo+hi)/2
            for dx,dz in [(0,0),(.125,0),(-.125,0),(0,.125),(0,-.125)]:
                origin=np.array([c[0]+dx,hi[1]+.1,c[2]+dz]);assert G.top_ray(parts,name,origin,.11,hi[1])
                assert not G.top_ray({n:t for n,t in parts.items() if n!=name},name,origin,.11,hi[1])
                rays.append({'top':name,'origin':origin.tolist()})
        result.update(passed=True,design_components=rows,design_negative_controls=controls,distributed_top_rays=rays,normal_min_dot=dots,normal_winding_corner_samples=sum(len(t)*3 for t in parts.values()),limitations=['Explicit dimensions are the authored artistic proposal, not user regulation or ergonomic constraints.','25 finite top rays and convex polygon dimensions are not safety, physics or gameplay validation.'])
    except Exception as e:result['error']=repr(e)
    a.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('PASS' if result['passed'] else 'FAIL',result.get('error',result['sha256']));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
