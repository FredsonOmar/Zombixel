"""Sample actual exported triangles for conveyor seam and support proximity.
python -B test_joints.py MODEL.glb. Requires numpy, no Blender/Godot.
"""
import sys
import numpy as np
import test_geometry as g

TOL = 1e-5

def point_faces_distance(p, triangles):
    # Distance to triangle interior projection or any of its three edges.
    a,b,c = triangles[:,0],triangles[:,1],triangles[:,2]
    ab,ac = b-a,c-a
    v=p-a
    d00=np.einsum('ij,ij->i',ab,ab); d01=np.einsum('ij,ij->i',ab,ac)
    d11=np.einsum('ij,ij->i',ac,ac); d20=np.einsum('ij,ij->i',v,ab); d21=np.einsum('ij,ij->i',v,ac)
    den=d00*d11-d01*d01; good=den>1e-20; safe=np.where(good,den,1.)
    u=(d11*d20-d01*d21)/safe; w=(d00*d21-d01*d20)/safe
    proj=a+u[:,None]*ab+w[:,None]*ac
    distances=np.where(good & (u>=0) & (w>=0) & (u+w<=1),np.linalg.norm(proj-p,axis=1),np.inf)
    for q,r in ((a,b),(b,c),(c,a)):
        edge=r-q; length=np.einsum('ij,ij->i',edge,edge)
        t=np.clip(np.einsum('ij,ij->i',p-q,edge)/np.where(length>1e-20,length,1.),0,1)
        distances=np.minimum(distances,np.linalg.norm(q+t[:,None]*edge-p,axis=1))
    return float(distances.min())

def proximity(a,b):
    # All unique vertices up to a deterministic cap; directions both ways.
    best=float('inf')
    for source,target in ((a,b),(b,a)):
        # Cylinder tangency spans the interior of an edge; its endpoints may
        # extend past the narrower belt. Include edge midpoints and centroids.
        samples=np.concatenate((source.reshape(-1,3),((source+np.roll(source,-1,axis=1))*.5).reshape(-1,3),source.mean(axis=1)))
        points=np.unique(samples,axis=0)
        if len(points)>1000: points=points[np.linspace(0,len(points)-1,1000,dtype=int)]
        for p in points:
            best=min(best,point_faces_distance(p,target))
            if best < 1e-7: return best
    return best

def intersects(a,b):
    # Actual triangle edges against opposite triangles, both directions.
    # Unlike vertex proximity, this observes a shaft crossing a bearing face.
    for source,target in ((a,b),(b,a)):
        ta=target[:,0];e1=target[:,1]-ta;e2=target[:,2]-ta
        for face in source:
            for start,end in zip(face,np.roll(face,-1,axis=0)):
                direction=end-start;h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h)
                valid=np.abs(det)>1e-12;inv=1/np.where(valid,det,1.);s=start-ta
                u=inv*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1)
                v=inv*(q@direction);t=inv*np.einsum('ij,ij->i',e2,q)
                if np.any(valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>=-1e-7)&(t<=1+1e-7)):return True
    return False

def required_names():
    names=set(g.NAMES)
    names.update('Axle_'+end for end in ('Low','High'))
    for end in ('Low','High'):
        names.update(('Crossmember_'+end,'Brace_'+end))
        names.update('Footplate_'+end+'_'+side for side in ('Left','Right'))
    for i in range(5):
        names.update(('Roller_'+str(i),'RollerAxle_'+str(i)))
        names.update('RollerBracket_'+str(i)+'_'+side for side in ('Left','Right'))
    return names

def inspect(nodes):
    groups=g.index_nodes(nodes); errors=[]; joints=[]; ground=[]
    for n in sorted(required_names()):
        if len(groups.get(n,[])) != 1: errors.append('required unique mesh: '+n)
    def one(n):
        a=groups.get(n,[])
        return a[0] if len(a)==1 else None
    def pair(a,b,limit=TOL):
        x,y=one(a),one(b)
        d=proximity(x,y) if x is not None and y is not None else None
        crossing=intersects(x,y) if d is not None and d>limit else False
        joints.append({'a':a,'b':b,'surface_distance_m':d,'triangle_intersection':crossing,'tolerance_m':limit})
        if d is None or (d>limit and not crossing): errors.append('joint disconnected: '+a+' -> '+b)
    for end in ('Low','High'):
        cap='Belt_End_'+end
        for belt in ('Belt_Top','Belt_Return'): pair(cap,belt)
        pair(cap,'Drum_'+end)
        pair('Axle_'+end,'Drum_'+end)
        for side in ('Left','Right'):pair('Axle_'+end,'Rail_'+side)
        for side in ('Left','Right'):
            support='Support_'+end+'_'+side; foot='Foot_'+end+'_'+side
            plate='Footplate_'+end+'_'+side
            pair(support,plate);pair(plate,foot);pair(support,'Rail_'+side)
            pair('Brace_'+end,support);pair('Crossmember_'+end,'Rail_'+side)
            f=one(foot)
            if f is not None:
                lo,hi=f.min(axis=(0,1)),f.max(axis=(0,1)); samples=[]
                for x in np.linspace(lo[0]+.2*(hi[0]-lo[0]),hi[0]-.2*(hi[0]-lo[0]),3):
                    for y in np.linspace(lo[1]+.2*(hi[1]-lo[1]),hi[1]-.2*(hi[1]-lo[1]),3):
                        h=g.REF.heights(f,x,y); z=float(min(h)) if len(h) else None
                        samples.append(z)
                        if z is None or abs(z)>TOL: errors.append('foot not grounded: '+foot)
                ground.append({'node':foot,'ground_z_samples':samples})
    for i in range(5):
        pair('Roller_'+str(i),'Belt_Top');pair('RollerAxle_'+str(i),'Roller_'+str(i))
        for side in ('Left','Right'):
            bracket='RollerBracket_'+str(i)+'_'+side
            pair('RollerAxle_'+str(i),bracket);pair(bracket,'Rail_'+side)
    return {'passed':not errors,'errors':errors,'joints':joints,'ground':ground,'required_component_count':len(required_names())}

def run(nodes):
    report=inspect(nodes)
    def mutation(name, delta=None, remove=False):
        return [(n, f+np.array(delta) if n==name and delta is not None else f)
                for n,f in nodes if not (remove and n==name)]
    tests={
        'missing_support':(mutation('Support_Low_Left',remove=True),'required unique mesh: Support_Low_Left'),
        'elevated_support':(mutation('Support_Low_Left',[0,0,.01]),'joint disconnected: Support_Low_Left -> Footplate_Low_Left'),
        'separated_belt':(mutation('Belt_End_Low',[0,0,1.0]),'joint disconnected: Belt_End_Low -> Belt_Top')}
    controls={}
    for name,(mutated,expected) in tests.items():
        r=inspect(mutated); controls[name]={'detected':expected in r['errors'],'expected_error':expected}
        if not controls[name]['detected']: report['errors'].append('mutation observer failed: '+name)
    report['negative_controls']=controls
    report['passed']=not report['errors']
    report['limitations']=['Contacts use sampled vertex-to-triangle distances plus actual edge/triangle intersections in both directions; not general containment/load-bearing certification.',
                           'Footprints lie on authored Z=0; seam/contact tolerance 1e-5 m. Axle/drum/bearing interpenetrations are intentional static joins, not operating mechanics.',
                           'Nonconvex belt end wraps require independent shell/continuity checks, not a convex SAT assertion.']
    return report

if __name__=='__main__': sys.exit(g.cli(run))
