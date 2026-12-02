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
    lo,hi=b; return np.array([[lo[0],lo[2],-hi[1]],[hi[0],hi[2],-lo[1]]],float)
B={n:conv((lo,hi)) for n,lo,hi in [
 ('Pad',[-.325,-.25,0],[.325,.25,.08]),('Pedestal',[-.13,-.13,.08],[.13,.13,.35]),
 ('Bottom',[-.32,-.22,.35],[.32,.22,.40]),('Back',[-.32,.18,.40],[.32,.22,1.30]),
 ('Left',[-.32,-.22,.40],[-.28,.18,1.30]),('Right',[.28,-.22,.40],[.32,.18,1.30]),
 ('Lower',[-.28,-.22,.40],[.28,-.18,1.08]),('SlotBack',[-.23,-.14,1.08],[.23,-.10,1.20]),
 ('SlotLeft',[-.28,-.22,1.08],[-.23,-.10,1.20]),('SlotRight',[.23,-.22,1.08],[.28,-.10,1.20]),
 ('Upper',[-.28,-.22,1.20],[.28,-.18,1.30]),('Top',[-.32,-.22,1.30],[.32,.22,1.35])] }
JOINTS=[('Pad','Pedestal',1,1),('Pedestal','Bottom',1,1),('Bottom','Back',1,1),('Bottom','Left',1,1),('Bottom','Right',1,1),('Bottom','Lower',1,1),('Left','SlotLeft',0,1),('Right','SlotRight',0,-1),('SlotLeft','SlotBack',0,1),('SlotRight','SlotBack',0,-1),('SlotLeft','Upper',1,1),('SlotRight','Upper',1,1),('Back','Top',1,1),('Left','Top',1,1),('Right','Top',1,1),('Upper','Top',1,1)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def match(raw):
    assert len(raw)==len(B),('expected twelve mesh nodes',list(raw))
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

def material_and_tangent(audit):
    expected={'Muted blue metal':([.09,.18,.25,1],.35,.6),'Mineral pad':([.38,.39,.35,1],0,.9),'Dark slot recess':([.025,.035,.04,1],.1,.8)}
    nodes={n['name']:n for n in audit.doc['nodes'] if 'mesh' in n}; assert len(nodes)==12
    lengths=[];assignments={}
    for name,node in nodes.items():
        wanted='Mineral pad' if name in ('Pad','Pedestal') else 'Dark slot recess' if name=='SlotBack' else 'Muted blue metal'
        mesh=audit.doc['meshes'][node['mesh']]; assert len(mesh['primitives'])==1
        prim=mesh['primitives'][0]; mat=audit.doc['materials'][prim['material']];assert mat['name']==wanted
        pbr=mat['pbrMetallicRoughness']; color,metal,rough=expected[wanted]
        assert np.max(abs(np.array(pbr['baseColorFactor'])-color))<1e-5 and abs(pbr['metallicFactor']-metal)<1e-5 and abs(pbr['roughnessFactor']-rough)<1e-5
        tang=np.asarray(audit.accessor(prim['attributes']['TANGENT'])[1],float);lens=np.linalg.norm(tang[:,:3],axis=1)
        assert np.all(np.isfinite(tang)) and np.all(abs(lens-1)<1e-4) and np.all(abs(abs(tang[:,3])-1)<1e-4)
        lengths.extend(lens.tolist());assignments[name]=wanted
    return {'assignments':assignments,'tangent_xyz_original_length_min':min(lengths),'tangent_xyz_original_length_max':max(lengths),'tangent_count':len(lengths),'factor_tolerance':1e-5}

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

def coplanar(A,Bb):
    alo,ahi=pods.bounds(A);blo,bhi=pods.bounds(Bb);bad=[]
    for axis in range(3):
        keep=[i for i in range(3) if i!=axis]
        widths=np.minimum(ahi[keep],bhi[keep])-np.maximum(alo[keep],blo[keep])
        for side in (0,1):
            if abs((alo,ahi)[side][axis]-(blo,bhi)[side][axis])<=TOL and np.all(widths>TOL): bad.append((axis,side,widths.tolist()))
    return bad

def first_hit(parts,origin,direction,length):
    hits=[(float(d),n) for n,t in parts.items() for d in pods.roof.ray_hits(t,np.array(origin,float),np.array(direction,float)) if 1e-8<d<=length]
    return min(hits) if hits else None

def verify(parts):
    assert set(parts)==set(B)
    dimensions={}
    for n,t in parts.items():
        actual=np.array(pods.bounds(t));assert np.max(abs(actual-B[n]))<TOL,('bounds',n,actual.tolist())
        shower.box_proof(t); dimensions[n]=actual.tolist()
        edges={}
        for tri in t:
            v=[tuple(np.round(q,7)) for q in tri]
            for u,w in zip(v,v[1:]+v[:1]):
                key=tuple(sorted((u,w)));edges[key]=edges.get(key,0)+(1 if u<w else -1)
        assert all(v==0 for v in edges.values()),('oriented edges',n)
    shapes={n:pods.shape(t) for n,t in parts.items()}
    pairs=[]
    for a,b in itertools.combinations(sorted(parts),2):
        depth=pods.sat(shapes[a],shapes[b]);assert depth<=TOL,('intersection',a,b,depth)
        bad=coplanar(parts[a],parts[b]); assert not bad,('coplanar overlap',a,b,bad)
        pairs.append({'a':a,'b':b,'sat_depth_m':depth})
    contacts=[]; controls=[]
    for a,b,axis,sign in JOINTS:
        c=interface(parts,a,b,axis,sign);assert c,('interface',a,b);contacts.append(c)
        for label,offset in [('gap',.02),('penetration',-.02)]:
            d=np.zeros(3);d[axis]=sign*offset;m=dict(parts);m[b]=parts[b]+d
            assert interface(m,a,b,axis,sign) is None;controls.append(a+'/'+b+':'+label)
        for n in (a,b):
            m=dict(parts);del m[n];assert interface(m,a,b,axis,sign) is None;controls.append(a+'/'+b+':removed_'+n)
        for n,face_sign in ((a,sign),(b,-sign)):
            plane=(B[a][1] if sign>0 else B[a][0])[axis]
            triangles=parts[n]; normals=pods.normals(triangles)
            candidates=[i for i,t in enumerate(triangles) if np.max(abs(t[:,axis]-plane))<=TOL and normals[i,axis]*face_sign>.99999]
            assert len(candidates)==2,('expected two face triangles',a,b,n,candidates)
            for idx in candidates:
                m=dict(parts);m[n]=np.delete(triangles,idx,axis=0)
                # Coverage alone can remain sufficient if the interface covers only
                # a subset of the larger face; independently demand the complete box.
                try: shower.box_proof(m[n])
                except (AssertionError,ValueError): pass
                else: raise AssertionError(('missing face triangle accepted',n,idx))
                controls.append(a+'/'+b+':face_triangle_removed_'+n+'_'+str(idx))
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
    leg=parts['Pad']; assert pods.sat(pods.shape(leg),pods.shape(leg))>TOL and coplanar(leg,leg)
    assert coplanar(leg,leg+np.array([.02,0,0]));controls.extend(['duplicate_box','partial_coplanar_overlap'])
    assert abs(pods.bounds(parts['Pad'])[0][1])<TOL
    assert abs(pods.bounds(parts['Pad']+np.array([0,.03,0]))[0][1])>TOL
    controls.append('whole_assembly_lifted')
    rays=[]
    for x,y in itertools.product(np.linspace(-.20,.20,9),np.linspace(1.09,1.19,5)):
        hit=first_hit(parts,[x,y,.5],[0,0,-1],1)
        assert hit and hit[1]=='SlotBack',('slot ray',x,y,hit);rays.append([float(x),float(y),hit[0]])
    for x,y in ((0,1.04),(0,1.24),(-.25,1.14),(.25,1.14)):
        hit=first_hit(parts,[x,y,.5],[0,0,-1],1);assert hit and hit[1] in ('Lower','Upper','SlotLeft','SlotRight'),hit
    without=dict(parts);del without['SlotBack'];assert first_hit(without,[0,1.14,.5],[0,0,-1],1)[1]!='SlotBack'
    plug=np.array([[[-.2,1.10,.21],[.2,1.10,.21],[0,1.19,.21]]]);m=dict(parts);m['plug']=plug
    assert first_hit(m,[0,1.14,.5],[0,0,-1],1)[1]=='plug'
    assert first_hit(parts,[0,.7,.5],[0,0,-1],1)[1]=='Lower'
    without=dict(parts);del without['Lower'];assert first_hit(without,[0,.7,.5],[0,0,-1],1)[1]!='Lower'
    for x,y in itertools.product((-.25,-.18,.18,.25),(.15,.25,.32)):
        assert first_hit(parts,[x,y,.5],[0,0,-1],1) is None
    controls.extend(['slot_back_removed','slot_front_plug','lower_face_removed'])
    # Independent placement/dimension mutation against recipe matcher.
    for name in parts:
        changed=dict(parts); changed[name]=parts[name]+np.array([.003,0,0])
        try: match(changed)
        except AssertionError: pass
        else: raise AssertionError(('shifted recipe accepted',name))
        controls.append(name+':recipe_shift')
    return {'dimensions_m':dimensions,'box_count':len(parts),'pairs':pairs,'interfaces':contacts,'negative_controls':controls,'slot_rays':rays,'tolerance_m':TOL}

def main():
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    out=(ROOT/'output/public-postal-mailbox').resolve(); report=a.report.resolve()
    if not report.is_relative_to(out) or report==a.model.resolve() or report.exists(): raise ValueError('report must be a new file inside owned output')
    result={'passed':False,'model':str(a.model),'script_sha256':sha(Path(__file__))}
    try:
        result['model_sha256']=sha(a.model);result['sha256']=result['model_sha256']
        deps=['ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
        result['dependency_hashes']={n:sha(ROOT/n) for n in deps}
        audit=pods.road.RoadAudit(a.model);resources=audit.run();assert not resources['errors'],resources['errors']
        result['original_normal_lengths']=raw_normal_lengths(audit);result['materials_and_tangents']=material_and_tangent(audit);raw,normals=pods.extract(audit)
        assert all(v>.9999 for v in normals.values()),('normal deviates from flat box winding',normals)
        parts,mapping=match(raw)
        result.update(verify(parts));result.update(node_mapping=mapping,normal_min_dot=normals,resource_warnings=resources['warnings'],passed=True)
        result['limitations']=['Static exported convex boxes, pair SAT and finite sampled rays only; no exact arithmetic or self-intersection guarantee.','Coplanar overlap uses position tolerance for projected widths; proven axis boxes only.','No engine, render, collision, safety or structural validation.']
    except Exception as e:result['error']=repr(e)
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8');print('PASS' if result['passed'] else 'FAIL',a.report,result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
