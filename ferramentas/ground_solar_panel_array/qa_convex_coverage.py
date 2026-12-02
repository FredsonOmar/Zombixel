"""Supplementary exported world-triangle audit. No model writes.

python -B ferramentas/ground_solar_panel_array/qa_convex_coverage.py MODEL.glb
Convex SAT reports positive interior overlap, not intended-joint classification.
Coverage checks leg bottom/base top and cell bottom/panel top via triangle clipping.
Tolerance 1e-5 m (export rounding); not engineering or collision certification.
"""
import hashlib, importlib.util, json, re, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pipe_geometry', ROOT/'ferramentas/industrial_pipe_rack/geometry.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
TOL = 1e-5
# Declared design dimensions, independent of the candidate's measured faces.
# Panel width 1.116 m; rail horizontal depth 0.09 m; slope 0.4.
STRIP_LENGTH = 1.116
STRIP_WIDTH = 0.09 * np.sqrt(1.0 + 0.4**2)
STRIP_AREA = STRIP_LENGTH * STRIP_WIDTH
STRIP_BUDGET = 2 * (STRIP_LENGTH + STRIP_WIDTH) * TOL

def unit(v):
    n = np.linalg.norm(v)
    return v/n if n > 1e-12 else None

def shape(t):
    t = np.asarray(t, dtype=float)
    if t.ndim != 3 or t.shape[1:] != (3,3) or not len(t) or not np.isfinite(t).all(): raise ValueError('invalid triangles')
    p = np.unique(t.reshape(-1,3),axis=0); center=p.mean(axis=0); normals=[]; edges=[]
    for tri in t:
        n=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
        if n is None: raise ValueError('degenerate triangle')
        if np.dot(n,center-tri[0])>0: n=-n
        if np.max((p-tri[0])@n)>TOL: raise ValueError('nonconvex or incomplete face')
        if not any(abs(np.dot(n,x))>1-1e-8 for x in normals): normals.append(n)
        for a,b in ((0,1),(1,2),(2,0)):
            e=unit(tri[b]-tri[a])
            if e is not None and not any(abs(np.dot(e,x))>1-1e-8 for x in edges): edges.append(e)
    # Convex hull supporting planes do not prove closure: enforce welded edge pairing.
    if g.closed_edges(t,TOL/10): raise ValueError('unclosed/nonmanifold mesh')
    return p,normals,edges

def overlap(a,b):
    pa,na,ea=a; pb,nb,eb=b
    axes=list(na)+list(nb)
    for x in ea:
        for y in eb:
            n=unit(np.cross(x,y))
            if n is not None and not any(abs(np.dot(n,z))>1-1e-8 for z in axes): axes.append(n)
    depth=float('inf')
    for n in axes:
        x=pa@n; y=pb@n
        d=min(x.max(),y.max())-max(x.min(),y.min())
        if d<=TOL: return False,float(d)
        depth=min(depth,float(d))
    return True,depth

def cross(a,b): return float(a[0]*b[1]-a[1]*b[0])
def clip(poly, tri):
    if cross(tri[1]-tri[0],tri[2]-tri[0])<0: tri=tri[::-1]
    for a,b in zip(tri,np.roll(tri,-1,axis=0)):
        out=[]
        for p,q in zip(poly,np.roll(poly,-1,axis=0)):
            dp=cross(b-a,p-a); dq=cross(b-a,q-a)
            if dp>=0: out.append(p)
            if (dp<0<dq) or (dq<0<dp): out.append(p+(q-p)*dp/(dp-dq))
        poly=np.array(out)
        if len(poly)<3: return np.empty((0,2))
    return poly

def area(poly):
    return abs(sum(cross(a,b) for a,b in zip(poly,np.roll(poly,-1,axis=0))))/2 if len(poly)>=3 else 0.

def hull(points):
    p=sorted(set(map(tuple,points)))
    def half(seq):
        h=[]
        for v in seq:
            while len(h)>=2 and cross(np.array(h[-1])-h[-2],np.array(v)-h[-1])<=0: h.pop()
            h.append(v)
        return h
    return np.asarray(half(p)[:-1]+half(p[::-1])[:-1])

def triangles_of_polygon(p):
    return [np.array([p[0],p[i],p[i+1]]) for i in range(1,len(p)-1)]

def face(t, direction):
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n=n/np.linalg.norm(n,axis=1)[:,None]
    # Winding might not face outward; orient using mesh centroid.
    center=t.reshape(-1,3).mean(axis=0); s=np.einsum('ij,ij->i',n,t.mean(axis=1)-center)
    n[s<0]*=-1
    ix=np.where(n@direction>1-1e-6)[0]
    if not len(ix): raise ValueError('required planar face missing')
    f=t[ix]; heights=f.reshape(-1,3)@direction
    if np.ptp(heights)>TOL: raise ValueError('face not planar')
    return f,float(heights.mean())

def coverage(upper,lower,direction, required='upper'):
    u,uh=face(upper,-direction); l,lh=face(lower,direction)
    # Face heights returned along different signed normals.
    gap=-uh-lh
    axis=np.eye(3)[np.argmin(np.abs(direction))]; x=unit(np.cross(direction,axis)); y=np.cross(direction,x)
    project=lambda tri: np.stack((tri@x,tri@y),axis=-1)
    ut=project(u); lt=project(l); footprint=lt if required=='lower' else ut
    expected=sum(area(t) for t in footprint)
    if required=='intersection':
        # Nominal complete panel/rail strip, not either solid's silhouette.
        # Keep this fixed under mutation so missing contact cannot shrink the target.
        expected=STRIP_AREA
        perimeter=2*(STRIP_LENGTH+STRIP_WIDTH)
    covered=sum(area(clip(a,b)) for a in ut for b in lt)
    if required!='intersection': perimeter=sum(np.linalg.norm(a-b) for t in footprint for a,b in zip(t,np.roll(t,-1,axis=0)))
    residue=max(0.,expected-covered); budget=perimeter*TOL
    passed=abs(gap)<=TOL and (covered>budget if required=='partial' else expected>0 and residue<=budget)
    return {'gap_m':gap,'area_m2':expected,'covered_m2':covered,'residue_m2':residue,'area_budget_m2':budget,'criterion':required,'passed':bool(passed)}

def coplanar(a,b):
    hits=[]
    for x in a:
        nx=unit(np.cross(x[1]-x[0],x[2]-x[0])); axis=np.argmax(np.abs(nx)); xx=np.delete(x,axis,axis=1)
        for y in b:
            if np.any(np.minimum(x.max(0),y.max(0))-np.maximum(x.min(0),y.min(0)) < -TOL): continue
            ny=unit(np.cross(y[1]-y[0],y[2]-y[0]))
            if nx@ny < 1-1e-6 or np.max(np.abs((y-x[0])@nx))>TOL: continue
            yy=np.delete(y,axis,axis=1); overlap_area=area(clip(xx,yy))
            budget=TOL*sum(np.linalg.norm(p-q) for p,q in zip(xx,np.roll(xx,-1,axis=0)))
            if overlap_area>budget: hits.append(float(overlap_area/abs(nx[axis])))
    return hits

def ground_check(t):
    h=float(np.min(t[:,:,1])); return h,abs(h)<=TOL

def assembly_ground(meshes):
    return all(ground_check(meshes[f'base_{i}_{s}'])[1] for i in range(3) for s in ('front','back'))

def ray_hits(triangles, origin, direction, length):
    # Moller-Trumbore, both sides, bounded segment; all world triangles.
    t=triangles; e1=t[:,1]-t[:,0]; e2=t[:,2]-t[:,0]
    p=np.cross(np.broadcast_to(direction,e2.shape),e2); det=np.einsum('ij,ij->i',e1,p)
    valid=np.abs(det)>1e-12; inv=np.zeros_like(det); inv[valid]=1/det[valid]
    s=origin-t[:,0]; u=np.einsum('ij,ij->i',s,p)*inv
    q=np.cross(s,e1); v=q@direction*inv; dist=np.einsum('ij,ij->i',e2,q)*inv
    return int(np.count_nonzero(valid & (u>=-1e-9) & (v>=-1e-9) & (u+v<=1+1e-9) & (dist>=0) & (dist<=length)))

def clearance(meshes):
    all_tri=np.concatenate(list(meshes.values())); up=np.array([0.,1.,0.]); X=np.array([1.,0.,0.]); samples=[]
    for i in range(3):
        a,b=meshes[f'panel_{i}'],meshes[f'panel_{i+1}']; f1=meshes[f'frame_{i}_right']; f2=meshes[f'frame_{i+1}_left']
        x=(f1[:,:,0].max()+f2[:,:,0].min())/2
        if f2[:,:,0].min()-f1[:,:,0].max()<=2*TOL: raise ValueError('no measurable panel gap')
        ns=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); ns/=np.linalg.norm(ns,axis=1)[:,None]; n=ns[np.argmax(abs(ns[:,1]))]; n=n if n[1]>0 else -n
        along=unit(np.cross(X,n)); p=a.reshape(-1,3); lo,hi=(p@along).min(),(p@along).max(); mid=p.mean(axis=0); mid[0]=x
        for fraction in (.35,.5,.65):
            center=mid+along*(lo+(hi-lo)*fraction-mid@along)
            samples.append(('panel_gap_'+str(i),center+n*.06,-n,.12))
    # Short vertical windows in bays, intentionally clear of posts and braces.
    for x in (-.9,.9):
        for z in (-.3,0.,.3): samples.append(('underside',np.array([x,.40,z]),-up,.25))
    results=[]
    for region,origin,direction,length in samples:
        hits=ray_hits(all_tri,origin,direction,length)
        mid=origin+direction*length*.5; axis=unit(np.cross(direction,X)); other=unit(np.cross(direction,axis)); r=.003
        blocker=np.array([[mid+axis*r+other*r,mid-axis*r+other*r,mid-other*r]])
        blocked=ray_hits(np.concatenate((all_tri,blocker)),origin,direction,length)>0
        results.append({'region':region,'origin_m':origin.tolist(),'direction':direction.tolist(),'length_m':length,'hits':hits,'synthetic_blocker_detected':blocked,'passed':hits==0 and blocked})
    return results

def main(path):
    data=path.read_bytes(); meshes=g.load_triangles(path); errors=[]; shapes={}; invalid={}
    for name,t in meshes.items():
        try: shapes[name]=shape(t)
        except Exception as e: invalid[name]=str(e)
    pairs=[]; names=sorted(shapes)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            pa,pb=shapes[a][0],shapes[b][0]
            if np.any(np.minimum(pa.max(axis=0),pb.max(axis=0))-np.maximum(pa.min(axis=0),pb.min(axis=0))<=TOL): continue
            hit,depth=overlap(shapes[a],shapes[b])
            if hit: pairs.append({'a':a,'b':b,'minimum_axis_overlap_m':depth})
    coverage_results=[]; controls=[]
    jobs=[]
    for i in range(3):
        for s in ('front','back'): jobs.append((f'leg_{i}_{s}',f'base_{i}_{s}',np.array([0.,1.,0.])))
    for i in range(4):
        panel=f'panel_{i}'
        if panel not in meshes: errors.append('missing '+panel); continue
        t=meshes[panel]; ns=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ns=ns/np.linalg.norm(ns,axis=1)[:,None]
        n=ns[np.argmax(np.abs(ns[:,1]))]; n=n if n[1]>0 else -n
        expected={f'cell_{i}_{r}_{c}' for r in range(6) for c in range(4)}
        cells=[name for name in meshes if re.fullmatch(rf'cell_{i}_\d+_\d+',name)]
        if set(cells)!=expected: errors.append(f'{panel}: cell inventory missing={sorted(expected-set(cells))}, extra={sorted(set(cells)-expected)}')
        jobs.extend((c,panel,n) for c in cells)
    for upper,lower,n in jobs:
        if upper not in meshes or lower not in meshes: errors.append('missing '+upper+' / '+lower); continue
        try:
            a,b=meshes[upper],meshes[lower]; result=coverage(a,b,n); result.update(upper=upper,lower=lower); coverage_results.append(result)
            if not result['passed']: errors.append('coverage '+upper+' / '+lower)
            tangent=unit(np.cross(n,np.eye(3)[np.argmin(np.abs(n))])); shift=np.ptp(a.reshape(-1,3)@tangent)+np.ptp(b.reshape(-1,3)@tangent)+1
            cases={'raised':(a+n*.002,b),'embedded':(a-n*.002,b),'lateral_loss':(a+tangent*shift,b),'removed_support':(a,b+tangent*shift)}
            outcomes={k:not coverage(x,y,n)['passed'] for k,(x,y) in cases.items()}
            controls.append({'upper':upper,'lower':lower,**outcomes})
            if not all(outcomes.values()): errors.append('negative control '+upper+' / '+lower)
        except Exception as e: errors.append(f'{upper} / {lower}: {type(e).__name__}: {e}')
    extra=[]; extra_controls=[]; ground=[]; up=np.array([0.,1.,0.]); X=np.array([1.,0.,0.]); Z=np.array([0.,0.,1.])
    inventory_expected={f'cell_{i}_{r}_{c}' for i in range(4) for r in range(6) for c in range(4)}
    inventory_actual={k for k in meshes if k.startswith('cell_')}
    if inventory_actual!=inventory_expected: errors.append('global cell inventory mismatch')
    for i in range(3):
        for side in ('front','back'):
            base=f'base_{i}_{side}'; leg=f'leg_{i}_{side}'
            if base in meshes:
                h,ok=ground_check(meshes[base])
                cases={'raised_2mm':not ground_check(meshes[base]+up*.002)[1],'buried_2mm':not ground_check(meshes[base]-up*.002)[1]}
                ground.append({'base':base,'bottom_y_m':h,'passed':ok,'controls':cases})
                if not ok or not all(cases.values()): errors.append('ground datum '+base)
            else: errors.append('missing ground '+base)
            extra.append(('leg_rail','rail_'+side,leg,up,'lower'))
            extra.append(('brace_leg',f'brace_{i}',leg,Z if side=='back' else -Z,'upper'))
    for i in range(4):
        panel=f'panel_{i}'
        if panel not in meshes: continue
        t=meshes[panel]; ns=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ns/=np.linalg.norm(ns,axis=1)[:,None]; n=ns[np.argmax(abs(ns[:,1]))]; n=n if n[1]>0 else -n
        longitudinal=unit(np.cross(X,n))
        for side,vec in (('left',-X),('right',X),('bottom',longitudinal),('top',-longitudinal)):
            extra.append(('frame_panel',f'frame_{i}_{side}',panel,vec,'lower' if side in ('left','right') else 'upper'))
        for side in ('bottom','top'):
            for edge,vec in (('left',X),('right',-X)):
                extra.append(('frame_corner',f'frame_{i}_{side}',f'frame_{i}_{edge}',vec,'upper'))
        for side in ('front','back'): extra.append(('panel_rail',panel,'rail_'+side,n,'intersection'))
    for kind,a,b,n,criterion in extra:
        try:
            ta,tb=meshes[a],meshes[b]; res=coverage(ta,tb,n,criterion); res.update(kind=kind,upper=a,lower=b); coverage_results.append(res)
            if not res['passed']: errors.append('coverage '+kind+' '+a+' / '+b)
            tangent=unit(np.cross(n,np.eye(3)[np.argmin(np.abs(n))])); shift=np.ptp(ta.reshape(-1,3)@tangent)+np.ptp(tb.reshape(-1,3)@tangent)+1
            cases={'separation_2mm':(ta+n*.002,tb),'burial_2mm':(ta-n*.002,tb),'lateral_loss':(ta+tangent*shift,tb),'removed_support':(ta,tb+tangent*shift)}
            outcomes={k:not coverage(x,y,n,criterion)['passed'] for k,(x,y) in cases.items()}
            if kind=='panel_rail':
                # Delete one actual support-face triangle: silhouette remains represented
                # by the other faces, but a real portion of the interface is missing.
                normal=np.cross(tb[:,1]-tb[:,0],tb[:,2]-tb[:,0]); normal/=np.linalg.norm(normal,axis=1)[:,None]
                center=tb.reshape(-1,3).mean(axis=0); normal[np.einsum('ij,ij->i',normal,tb.mean(axis=1)-center)<0]*=-1
                idx=np.where(normal@n>1-1e-6)[0][0]
                damaged=np.delete(tb,idx,axis=0)
                bad=coverage(ta,damaged,n,criterion)
                outcomes['partial_face_loss_rejected']=bool(not bad['passed'] and bad['residue_m2']>bad['area_budget_m2'])
                # Narrow the actual rail top along the panel incline, leaving it
                # coplanar: a smaller positive patch must not pass.
                transverse=unit(np.cross(X,n)); center=tb.reshape(-1,3).mean(axis=0)
                narrow=tb-0.5*((tb-center)@transverse)[...,None]*transverse
                small=coverage(ta,narrow,n,criterion)
                outcomes['insufficient_area_rejected']=bool(not small['passed'] and small['covered_m2']>0 and small['residue_m2']>small['area_budget_m2'])
                # Place the panel's end at the rail top's transverse midpoint.
                # This guarantees a genuinely partial, nonzero intersection.
                panel_face,_=face(ta,-n); rail_face,_=face(tb,n)
                rail_coords=rail_face.reshape(-1,3)@transverse
                panel_coords=panel_face.reshape(-1,3)@transverse
                delta=(rail_coords.min()+rail_coords.max())/2-panel_coords.max()
                shifted=coverage(ta+transverse*delta,tb,n,criterion)
                outcomes['partial_contact_loss_rejected']=bool(not shifted['passed'] and 0<shifted['covered_m2']<STRIP_AREA-STRIP_BUDGET)
            extra_controls.append({'kind':kind,'upper':a,'lower':b,**outcomes})
            if not all(outcomes.values()): errors.append('negative control '+kind+' '+a+' / '+b)
        except Exception as e: errors.append(f'{kind} {a} / {b}: {type(e).__name__}: {e}')
    exterior=[]
    for i,a in enumerate(names):
        for b in names[i+1:]:
            pa,pb=shapes[a][0],shapes[b][0]
            if np.any(np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0)) < -TOL): continue
            hit=coplanar(meshes[a],meshes[b])
            if hit: exterior.append({'a':a,'b':b,'triangle_overlap_areas_m2':hit})
    if exterior: errors.append(f'{len(exterior)} same-direction exterior coplanar mesh pairs')
    for name in ('base_0_front','cell_0_0_0','frame_0_left'):
        if name not in shapes: errors.append('missing duplicate control '+name); continue
        sat=overlap(shapes[name],shapes[name])[0]; cp=bool(coplanar(meshes[name],meshes[name]))
        extra_controls.append({'duplicate':name,'sat_detected':sat,'coplanar_detected':cp})
        if not sat or not cp: errors.append('duplicate control '+name)
    if 'base_0_front' in meshes:
        t=meshes['base_0_front']; dx=np.ptp(t[:,:,0])*.5
        partial=bool(coplanar(t,t+X*dx)); controls.append({'coplanar_partial_box_detected':partial})
        if not partial: errors.append('partial coplanar control')
    controls.extend(extra_controls)
    ground_assembly={}
    try:
        shifted={sign: not assembly_ground({name:t+up*delta for name,t in meshes.items()}) for sign,delta in (('raised_2mm',.002),('buried_2mm',-.002))}
        ground_assembly={'datum_y_m':0.,'all_bases_on_datum':assembly_ground(meshes),'whole_assembly_translation_controls':shifted,'note':'all mesh triangles translated before the same absolute datum check'}
        if not ground_assembly['all_bases_on_datum'] or not all(shifted.values()): errors.append('whole assembly ground datum control')
    except Exception as e: errors.append('whole assembly ground: '+str(e))
    ray_samples=[]
    try:
        ray_samples=clearance(meshes)
        if not all(r['passed'] for r in ray_samples): errors.append('sampled clearance or blocker control failed')
    except Exception as e: errors.append(f'clearance: {type(e).__name__}: {e}')
    if invalid: errors.append('nonconvex or invalid components: '+', '.join(invalid))
    # Deliberate duplicates and translated component prove SAT observer positive/negative.
    if shapes:
        first=names[0]; p,n,e=shapes[first]; duplicate=overlap(shapes[first],shapes[first])[0]; moved=overlap(shapes[first],(p+np.array([100.,0,0]),n,e))[0]
        controls.append({'sat_duplicate_detected':duplicate,'sat_separated_rejected':not moved})
        if not duplicate or moved: errors.append('SAT control failure')
    else: errors.append('no convex meshes')
    if pairs: errors.append(f'{len(pairs)} positive-volume convex overlaps; classify intended joints individually')
    return {'passed':not errors,'model':str(path.resolve()),'sha256':hashlib.sha256(data).hexdigest(),'tolerance_m':TOL,'panel_rail_nominal':{'panel_width_m':STRIP_LENGTH,'rail_horizontal_depth_m':0.09,'slope':0.4,'inclined_width_m':STRIP_WIDTH,'area_m2':STRIP_AREA,'area_budget_m2':STRIP_BUDGET},'mesh_count':len(meshes),'convex_count':len(shapes),'invalid':invalid,'overlaps':pairs,'coverage':coverage_results,'ground_datum':ground,'whole_assembly_datum':ground_assembly,'clearance_samples':ray_samples,'cell_inventory':{'expected':len(inventory_expected),'actual':len(inventory_actual),'missing':sorted(inventory_expected-inventory_actual),'extra':sorted(inventory_actual-inventory_expected)},'exterior_coplanar':exterior,'negative_controls':controls,'errors':errors,'limitations':['overlap depth is minimum SAT projection, not volume or penetration vector','all overlaps reported, including intended joints; no automatic exemption','panel-rail strip target is fixed from nominal design dimensions; measured contact uses actual coplanar faces','clearance is finite short ray segments only, not proof that entire gap or underside is open','coplanar scan compares distinct convex components and uses triangle winding; excludes self-overlaps and normal attributes','no structural, engine, collision or visual certification']}

if __name__=='__main__':
    try: result=main(Path(sys.argv[1]))
    except Exception as e: result={'passed':False,'errors':[f'{type(e).__name__}: {e}']}
    print(json.dumps(result,indent=2,allow_nan=False)); sys.exit(0 if result['passed'] else 1)
