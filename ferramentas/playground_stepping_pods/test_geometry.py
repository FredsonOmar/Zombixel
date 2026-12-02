"""Offline exported five-pod geometry audit. Usage: MODEL --report REPORT.
Checks static convex meshes only, not gameplay, safety, rendering or engine import.
"""
import argparse, hashlib, importlib.util, itertools, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOL = 1e-5

def load(path):
    spec = importlib.util.spec_from_file_location(path.stem + '_pods_helper', path)
    obj = importlib.util.module_from_spec(spec); spec.loader.exec_module(obj); return obj

road = load(ROOT/'ferramentas/roadside_return_point/audit.py')
roof = load(ROOT/'ferramentas/plaza_clock_tower/roof_check.py')
clipper = load(ROOT/'ferramentas/park_drinking_fountain/validate_supports.py')

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def bounds(t): return t.reshape(-1,3).min(0), t.reshape(-1,3).max(0)
def normals(t):
    n = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0]); lengths=np.linalg.norm(n,axis=1)
    if np.any(lengths < 1e-12): raise ValueError('degenerate triangle')
    return n/lengths[:,None]

def extract(audit):
    doc=audit.doc; parts={}; normal_min={}
    def walk(i,parent,anc):
        if i in anc: raise ValueError('node cycle')
        node=doc['nodes'][i]
        if 'matrix' in node: local=np.array(node['matrix'],float).reshape((4,4),order='F')
        else:
            x,y,z,w=node.get('rotation',[0,0,0,1]); local=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1]],float) @ np.diag([*node.get('scale',[1,1,1]),1]); local[:3,3]=node.get('translation',[0,0,0])
        world=parent@local
        if 'mesh' in node:
            name=node.get('name',''); assert name not in parts, ('duplicate node name',name)
            det=np.linalg.det(world[:3,:3]); assert det>0, ('mirrored or singular transform',name,det)
            triangles=[]; dots=[]
            for p in doc['meshes'][node['mesh']]['primitives']:
                assert p.get('mode',4)==4
                attrs=p['attributes']; pos=np.asarray(audit.accessor(attrs['POSITION'])[1],float); norm=np.asarray(audit.accessor(attrs['NORMAL'])[1],float)
                v=(np.c_[pos,np.ones(len(pos))]@world.T)[:,:3]
                ids=np.asarray(audit.accessor(p['indices'])[1],int).reshape(-1,3) if 'indices' in p else np.arange(len(v)).reshape(-1,3)
                t=v[ids]; n=normals(t); wn=norm@np.linalg.inv(world[:3,:3]); lens=np.linalg.norm(wn,axis=1); assert np.all(lens>1e-10); wn/=lens[:,None]
                dots.extend(np.einsum('ij,ikj->ik',n,wn[ids]).ravel()); triangles.extend(t)
            parts[name]=np.asarray(triangles); normal_min[name]=float(min(dots)); assert normal_min[name]>0, ('normal opposed to winding',name,normal_min[name])
        for c in node.get('children',[]): walk(c,world,anc|{i})
    for i in doc['scenes'][doc.get('scene',0)]['nodes']: walk(i,np.eye(4),set())
    return parts, normal_min

def directions(v):
    lengths=np.linalg.norm(v,axis=1); v=v[lengths>1e-9]; v=v/np.linalg.norm(v,axis=1)[:,None]
    # Unoriented axes; retain 6 decimal places, far below positional tolerance.
    for a in v:
        for x in a:
            if abs(x)>1e-8:
                if x<0: a*=-1
                break
    return np.unique(np.round(v,6),axis=0)

def shape(t):
    verts=np.unique(np.round(t.reshape(-1,3),8),axis=0); n=normals(t)
    volume=float(np.sum(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])))/6)
    assert volume>0, ('nonpositive signed volume',volume)
    # All face planes support all vertices: necessary convexity and outward winding.
    for tri,axis in zip(t,n):
        assert np.max((verts-tri[0])@axis)<TOL, 'nonconvex or inverted face'
    # Exclude triangulation diagonals: only edges between distinct face planes
    # contribute separating axes for a convex polyhedron.
    edge_map={}
    for tri, axis in zip(t,n):
        for u,v in zip(tri,np.roll(tri,-1,axis=0)):
            key=tuple(sorted((tuple(np.round(u,7)),tuple(np.round(v,7)))))
            edge_map.setdefault(key,[]).append(axis)
    edge_vectors=[]
    for (u,v),adj in edge_map.items():
        assert len(adj)==2, ('nonmanifold edge',u,v,len(adj))
        if np.dot(adj[0],adj[1])<1-1e-7: edge_vectors.append(np.array(v)-u)
    return verts,directions(n),directions(np.asarray(edge_vectors))

def sat(a,b):
    va,na,ea=a; vb,nb,eb=b
    axes=np.concatenate([na,nb,np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3)])
    lengths=np.linalg.norm(axes,axis=1); axes=axes[lengths>1e-8]; axes/=np.linalg.norm(axes,axis=1)[:,None]
    # Chunk to avoid unexpectedly large allocation.
    best=float('inf')
    for chunk in np.array_split(axes,max(1,(len(axes)+2047)//2048)):
        pa=va@chunk.T; pb=vb@chunk.T
        depth=np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0))
        best=min(best,float(depth.min()))
        if best < -TOL: break
    return best

def contact(parts,lower,upper,foot):
    if lower not in parts or upper not in parts: return None
    return clipper.coverage(parts,lower,upper,foot)

def datum(parts):
    return all(f'Pad_{i:02d}' in parts and abs(bounds(parts[f'Pad_{i:02d}'])[0][1])<=TOL for i in range(1,6))

def top_ray(parts, name, origin, length, expected_y):
    # Test the first hit against the complete assembly on a bounded segment.
    hits=[(d,n) for n,t in parts.items() for d in roof.ray_hits(t,origin,np.array([0.,-1.,0.])) if d<=length]
    if not hits: return False
    d,n=min(hits)
    return n==name and abs(origin[1]-d-expected_y)<=TOL

def core(parts, run_controls=True):
    required={f'{kind}_{i:02d}' for kind in ('Top','Stem','Pad') for i in range(1,6)}
    assert set(parts)==required, ('parts mismatch',sorted(set(parts)-required),sorted(required-set(parts)))
    dimensions={n:{'min':bounds(t)[0].tolist(),'max':bounds(t)[1].tolist(),'extent':(bounds(t)[1]-bounds(t)[0]).tolist()} for n,t in parts.items()}
    assert datum(parts), 'ground datum'
    contacts=[]; controls=[]
    for i in range(1,6):
        for lower,upper,foot in [(f'Pad_{i:02d}',f'Stem_{i:02d}','upper'),(f'Stem_{i:02d}',f'Top_{i:02d}','lower')]:
            c=contact(parts,lower,upper,foot); assert c, ('interface failure',lower,upper); contacts.append(c)
            if run_controls:
                for label,delta in [('gap',[0,.03,0]),('buried',[0,-.03,0]),('separated',[2,0,0])]:
                    modified=dict(parts); modified[upper]=parts[upper]+np.array(delta)
                    assert contact(modified,lower,upper,foot) is None, ('negative control accepted',lower,upper,label)
                    controls.append(f'{lower}/{upper}:{label}')
                modified=dict(parts); del modified[lower]; assert contact(modified,lower,upper,foot) is None
                controls.append(f'{lower}/{upper}:removed_lower')
                modified=dict(parts); del modified[upper]; assert contact(modified,lower,upper,foot) is None
                controls.append(f'{lower}/{upper}:removed_upper')
                # Overlap a quarter of the narrower X extent, retaining positive contact.
                llo,lhi=bounds(parts[lower]); ulo,uhi=bounds(parts[upper])
                lw=lhi[0]-llo[0]; uw=uhi[0]-ulo[0]
                shift=(llo[0]+lhi[0]-ulo[0]-uhi[0])/2+(lw+uw)/2-min(lw,uw)/4
                modified=dict(parts); modified[upper]=parts[upper]+np.array([shift,0,0])
                height=bounds(parts[lower])[1][1]
                lf=clipper.plane_faces(parts[lower],height,1); uf=clipper.plane_faces(modified[upper],height,-1)
                overlap=sum(clipper.projected_overlap(u[:,[0,2]],l[:,[0,2]]) for u in uf for l in lf)
                assert overlap>1e-9, ('partial control has no positive contact',lower,upper,overlap)
                assert contact(modified,lower,upper,foot) is None, ('partial footprint accepted',lower,upper)
                controls.append(f'{lower}/{upper}:partial_footprint')
    shapes={n:shape(t) for n,t in parts.items()}; pairs=[]
    for a,b in itertools.combinations(sorted(parts),2):
        d=sat(shapes[a],shapes[b]); assert d<=TOL, ('interpenetration',a,b,d)
        alo,ahi=bounds(parts[a]); blo,bhi=bounds(parts[b])
        if np.all(np.minimum(ahi,bhi)-np.maximum(alo,blo)>=-TOL):
            bad=clipper.same_facing_overlap(parts[a],parts[b]); assert not bad, ('same-facing coplanar overlap',a,b,bad[:2])
        pairs.append({'a':a,'b':b,'minimum_sat_overlap_m':d,'same_facing_coplanar_checked':True})
    if run_controls:
        lifted={n:t+np.array([0,.03,0]) for n,t in parts.items()}
        assert not datum(lifted); controls.append('whole_assembly_lifted_datum')
        for n in ('Top_01','Stem_01','Pad_01'):
            assert sat(shapes[n],shapes[n])>TOL; controls.append(n+':duplicate_sat')
            assert clipper.same_facing_overlap(parts[n],parts[n]); controls.append(n+':duplicate_coplanar')
            partial=parts[n]+np.array([.02,0,0]); assert clipper.same_facing_overlap(parts[n],partial)
            controls.append(n+':partial_coplanar_overlap')
            displaced=shape(parts[n]+np.array([.01,0,0])); assert sat(shapes[n],displaced)>TOL
            distant=shape(parts[n]+np.array([10.,0,0])); assert sat(shapes[n],distant)<-TOL
            controls.extend([n+':translated_penetration_sat',n+':separated_sat'])
        # Finite center rays test first hit on the whole assembly, not an AABB.
        rays=[]
        for i in range(1,6):
            name=f'Top_{i:02d}'; lo,hi=bounds(parts[name]); center=(lo+hi)/2
            origin=np.array([center[0],hi[1]+.1,center[2]])
            length=.11
            assert top_ray(parts,name,origin,length,hi[1]), ('missing top ray',name)
            without={k:v for k,v in parts.items() if k!=name}
            assert not top_ray(without,name,origin,length,hi[1])
            rays.append({'top':name,'origin_m':origin.tolist(),'length_m':length,'expected_y_m':float(hi[1])})
            controls.append(name+':missing_top_ray')
    centers={f'Top_{i:02d}':((bounds(parts[f'Top_{i:02d}'])[0]+bounds(parts[f'Top_{i:02d}'])[1])/2).tolist() for i in range(1,6)}
    spacing=[{'a':a,'b':b,'horizontal_center_distance_m':float(np.linalg.norm((np.array(centers[a])-np.array(centers[b]))[[0,2]]))} for a,b in itertools.combinations(centers,2)]
    return {'dimensions_m':dimensions,'top_centers_m':centers,'top_spacing_m':spacing,'finite_top_rays':rays if run_controls else [],'interfaces':contacts,'pairs':pairs,'negative_controls':controls,'tolerance_m':TOL}

def main():
    p=argparse.ArgumentParser(); p.add_argument('model',type=Path); p.add_argument('--report',type=Path,required=True); a=p.parse_args()
    result={'passed':False,'model':str(a.model),'script_sha256':sha(Path(__file__))}
    try:
        result['model_sha256']=sha(a.model); audit=road.RoadAudit(a.model); resource=audit.run()
        assert not resource['errors'], resource['errors']
        parts,norm=extract(audit); result.update(core(parts)); result['normal_min_dot']=norm
        result['resource_warnings']=resource['warnings']; result['passed']=True
        result['limitations']=['Convex static exported parts and all distinct pairs checked using floating-point SAT, 1e-5 m position tolerance and 6-decimal direction deduplication; not exact arithmetic or a proof of within-component self-intersection freedom.','Coplanar helper ignores projected triangle overlaps at or below 1e-9 m².','Five finite center rays sample top presence only; they do not certify full top coverage.','Dimensions and pairwise center spacing are measured, not constrained by the approximate artistic proposal.','No structural or safety assessment, engine import, collision or visual validation.']
    except Exception as exc: result['error']=repr(exc)
    a.report.parent.mkdir(parents=True,exist_ok=True); a.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(('PASS' if result['passed'] else 'FAIL'),a.report,result.get('error',''))
    return 0 if result['passed'] else 1
if __name__=='__main__': sys.exit(main())
