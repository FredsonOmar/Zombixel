"""Audit the exported nine-box planter. MODEL --report REPORT; no engine needed."""
import argparse, hashlib, importlib.util, itertools, json, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
def load(path):
    spec=importlib.util.spec_from_file_location('planter_'+path.stem,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
pods=load(ROOT/'ferramentas/playground_stepping_pods/test_geometry.py')
shower=load(ROOT/'ferramentas/public_outdoor_shower/test_geometry.py')
clip=pods.clipper; TOL=pods.TOL
# Recipe coordinates x,y(horizontal),z(up) mapped to glTF x,y(up),z(horizontal).
def conv(b):
    lo,hi=b; return np.array([[lo[0],lo[2],lo[1]],[hi[0],hi[2],hi[1]]],float)
B={}
for x,y in itertools.product((-1,1),repeat=2):
    B[f'leg_{x}_{y}']=conv(([x*.82-.06,y*.32-.06,0],[x*.82+.06,y*.32+.06,.50]))
B['bottom']=conv(([-.9,-.4,.50],[.9,.4,.55]))
for s in (-1,1):
    B[f'long_{s}']=conv(([-.9,min(s*.35,s*.4),.55],[.9,max(s*.35,s*.4),.85]))
    B[f'short_{s}']=conv(([min(s*.85,s*.9),-.35,.55],[max(s*.85,s*.9),.35,.85]))
JOINTS=[(leg,'bottom',1,1) for leg in B if leg.startswith('leg_')]
JOINTS += [('bottom',n,1,1) for n in B if n.startswith(('long_','short_'))]
JOINTS += [(f'short_{x}',f'long_{z}',2,z) for x,z in itertools.product((-1,1),repeat=2)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def match(raw):
    assert len(raw)==len(B),('expected nine mesh nodes',list(raw))
    remaining=dict(raw); out={}; mapping={}
    for n,expected in B.items():
        found=[k for k,t in remaining.items() if np.max(np.abs(np.array(pods.bounds(t))-expected))<TOL]
        assert len(found)==1,('bounds or placement',n,found)
        k=found[0];out[n]=remaining.pop(k);mapping[n]=k
    return out,mapping

def raw_normal_lengths(audit):
    lengths=[]
    for mesh in audit.doc['meshes']:
        for prim in mesh['primitives']:
            normals=np.asarray(audit.accessor(prim['attributes']['NORMAL'])[1],float)
            lens=np.linalg.norm(normals,axis=1)
            assert np.all(np.isfinite(lens)) and np.all(np.abs(lens-1)<1e-4),('original NORMAL length',float(lens.min()),float(lens.max()))
            lengths.extend(lens.tolist())
    assert lengths
    return {'min':min(lengths),'max':max(lengths),'count':len(lengths),'tolerance':1e-4}

def interface(parts,a,b,axis,sign):
    if a not in parts or b not in parts:return None
    A,Bb=parts[a],parts[b];alo,ahi=pods.bounds(A);blo,bhi=pods.bounds(Bb)
    plane=(ahi if sign>0 else alo)[axis]; other=(blo if sign>0 else bhi)[axis]
    if abs(plane-other)>TOL:return None
    def faces(t,d):
        ns=pods.normals(t);return t[(np.max(abs(t[:,:,axis]-plane),axis=1)<=TOL)&(ns[:,axis]*d>.99999)]
    fa,fb=faces(A,sign),faces(Bb,-sign)
    keep=[i for i in range(3) if i!=axis]
    if not len(fa) or not len(fb):return None
    area=sum(clip.projected_overlap(x[:,keep],y[:,keep]) for x in fa for y in fb)
    # Independent recipe intersection footprint, not candidate-derived coverage.
    low=np.maximum(B[a][0,keep],B[b][0,keep]);high=np.minimum(B[a][1,keep],B[b][1,keep])
    widths=high-low; nominal=float(np.prod(widths));atol=float(2*sum(widths)*TOL)
    if nominal<=0 or abs(area-nominal)>atol:return None
    return {'a':a,'b':b,'axis':axis,'gap_m':float(other-plane),'covered_m2':float(area),'required_m2':nominal,'area_tolerance_m2':atol}

def first_hit(parts,origin,direction,length):
    hits=[(float(d),n) for n,t in parts.items() for d in pods.roof.ray_hits(t,np.array(origin,float),np.array(direction,float)) if 1e-8<d<=length]
    return min(hits) if hits else None

def verify(parts):
    assert set(parts)==set(B)
    dimensions={}
    for n,t in parts.items():
        actual=np.array(pods.bounds(t));assert np.max(abs(actual-B[n]))<TOL,('bounds',n,actual.tolist())
        shower.box_proof(t); dimensions[n]=actual.tolist()
    shapes={n:pods.shape(t) for n,t in parts.items()}
    pairs=[]
    for a,b in itertools.combinations(sorted(parts),2):
        depth=pods.sat(shapes[a],shapes[b]);assert depth<=TOL,('intersection',a,b,depth)
        bad=clip.same_facing_overlap(parts[a],parts[b]);assert not bad,('coplanar overlap',a,b,bad[:2])
        pairs.append({'a':a,'b':b,'sat_depth_m':depth})
    contacts=[]; controls=[]
    for a,b,axis,sign in JOINTS:
        c=interface(parts,a,b,axis,sign);assert c,('interface',a,b);contacts.append(c)
        for label,offset in [('gap',.02),('penetration',-.02)]:
            d=np.zeros(3);d[axis]=sign*offset;m=dict(parts);m[b]=parts[b]+d
            assert interface(m,a,b,axis,sign) is None;controls.append(a+'/'+b+':'+label)
        for n in (a,b):
            m=dict(parts);del m[n];assert interface(m,a,b,axis,sign) is None;controls.append(a+'/'+b+':removed_'+n)
        # Translate in tangent direction to retain positive but incomplete overlap.
        tangent=next(i for i in range(3) if i!=axis and min(B[a][1,i],B[b][1,i])-max(B[a][0,i],B[b][0,i])>TOL)
        d=np.zeros(3);d[tangent]=(B[a][1,tangent]+B[b][1,tangent]-B[a][0,tangent]-B[b][0,tangent])/2
        # Shift by half the nominal overlap width from aligned relative position.
        d[tangent]=(B[a][1,tangent]-B[b][0,tangent])-(min(B[a][1,tangent],B[b][1,tangent])-max(B[a][0,tangent],B[b][0,tangent]))/2
        m=dict(parts);m[b]=parts[b]+d
        alo,ahi=pods.bounds(parts[a]);blo,bhi=pods.bounds(m[b]);keep=[i for i in range(3) if i!=axis]
        overlap=np.minimum(ahi[keep],bhi[keep])-np.maximum(alo[keep],blo[keep])
        assert np.all(overlap>TOL),('partial mutation lost all contact',a,b,overlap)
        assert interface(m,a,b,axis,sign) is None;controls.append(a+'/'+b+':partial')
    leg=parts['leg_-1_-1']; assert pods.sat(pods.shape(leg),pods.shape(leg))>TOL and clip.same_facing_overlap(leg,leg)
    assert clip.same_facing_overlap(leg,leg+np.array([.02,0,0]));controls.extend(['duplicate_box','partial_coplanar_overlap'])
    assert all(abs(pods.bounds(parts[n])[0][1])<TOL for n in parts if n.startswith('leg_'))
    assert all(abs(pods.bounds(parts[n]+np.array([0,.03,0]))[0][1])>TOL for n in parts if n.startswith('leg_'));controls.append('lifted_ground')
    rays=[]
    for x,z in itertools.product(np.linspace(-.75,.75,5),np.linspace(-.28,.28,5)):
        origin=[float(x),.95,float(z)]; hit=first_hit(parts,origin,[0,-1,0],.5)
        assert hit and hit[1]=='bottom' and abs((.95-hit[0])-.55)<TOL,('cavity ray',origin,hit)
        rays.append(origin)
    # From the free space under the center: first upward hit must be bottom underside.
    under=[]
    for x,z in itertools.product((-.5,0,.5),(-.2,0,.2)):
        origin=[x,.05,z];hit=first_hit(parts,origin,[0,1,0],.5)
        assert hit and hit[1]=='bottom' and abs(.05+hit[0]-.50)<TOL,('underside',origin,hit);under.append(origin)
    without=dict(parts);del without['bottom'];assert first_hit(without,[0,.95,0],[0,-1,0],.5) is None
    blocker=np.array([[[-.1,.7,-.1],[.1,.7,-.1],[0,.7,.1]]]);m=dict(parts);m['blocker']=blocker
    assert first_hit(m,[0,.95,0],[0,-1,0],.5)[1]=='blocker';controls.extend(['missing_bottom_ray','cavity_blocker'])
    for n,delta in [('bottom',[0,.01,0]),('long_1',[.01,0,0])]:
        m=dict(parts);m[n]=parts[n]+np.array(delta)
        try:match(m)
        except AssertionError:controls.append(n+':wrong_location')
        else:raise AssertionError('wrong location accepted')
    m=dict(parts);m['bottom']=parts['bottom']*np.array([.95,1,1])
    try:match(m)
    except AssertionError:controls.append('bottom:wrong_dimension')
    else:raise AssertionError('wrong dimension accepted')
    return {'dimensions_m':dimensions,'box_count':len(parts),'pairs':pairs,'interfaces':contacts,'negative_controls':controls,'cavity_down_rays':rays,'underside_up_rays':under,'tolerance_m':TOL}

def main():
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    result={'passed':False,'model':str(a.model),'script_sha256':sha(Path(__file__))}
    try:
        result['model_sha256']=sha(a.model);result['sha256']=result['model_sha256']
        deps=['ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
        result['dependency_hashes']={n:sha(ROOT/n) for n in deps}
        audit=pods.road.RoadAudit(a.model);resources=audit.run();assert not resources['errors'],resources['errors']
        result['original_normal_lengths']=raw_normal_lengths(audit);raw,normals=pods.extract(audit)
        assert all(v>.9999 for v in normals.values()),('normal deviates from flat box winding',normals)
        parts,mapping=match(raw)
        result.update(verify(parts));result.update(node_mapping=mapping,normal_min_dot=normals,resource_warnings=resources['warnings'],passed=True)
        result['limitations']=['Static exported convex boxes, pair SAT and finite sampled rays only; no exact arithmetic or self-intersection guarantee.','Coplanar projected overlaps <=1e-9 m² ignored by helper.','No engine, render, collision, safety or structural validation.']
    except Exception as e:result['error']=repr(e)
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8');print('PASS' if result['passed'] else 'FAIL',a.report,result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
