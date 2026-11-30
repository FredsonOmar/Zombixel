"""Offline hopper shell, passage and finite wall-ray checks; no engine required."""
import collections
import sys
import numpy as np
import geometry_common as c

WALLS=('wall_north','wall_south','wall_east','wall_west')
PREFIXES=('top_rim_','throat_','frame_','leg_','footing_','brace_')

def shell(f):
    edges=collections.Counter()
    for face in f:
        p=[tuple(x) for x in np.round(face,5)]
        for a,b in zip(p,p[1:]+p[:1]): edges[(a,b)]+=1
    bad=sum(n != 1 or edges[(b,a)] != 1 for (a,b),n in list(edges.items()))
    volume=float(np.einsum('ij,ij->i',f[:,0,:],np.cross(f[:,1,:],f[:,2,:])).sum()/6)
    return bad, volume

def wall_hit(f, axis, center, z):
    # axis is horizontal direction; the ray is an infinite line, then
    # restricted to the expected half-space away from the opening center.
    other=1-axis
    return c.heights(f[:,:,[other,2,axis]],center[other],z)

def run(nodes):
    errors=[]; checks={}
    def check(ok, message):
        if not ok: errors.append(message)
    names=[n for n,_ in nodes]
    for name in WALLS: check(any(n==name or n.startswith(name+'_') for n in names),'missing '+name)
    for prefix in PREFIXES: check(any(n.startswith(prefix) for n in names),'missing '+prefix)
    shells=[]
    for name,f in nodes:
        bad,vol=shell(f); shells.append({'node':name,'bad_directed_edges':bad,'signed_volume':vol})
        check(bad==0 and vol>1e-9,'open, nonmanifold or reversed shell: '+name)
    checks['shells']=shells
    # Controls independently exercise boundary and reversed winding failures.
    f=nodes[0][1]; bad,vol=shell(f)
    cb,cv=shell(f[:-1]); rb,rv=shell(f[:,::-1,:])
    controls={'removed_triangle_rejected':cb>0,'reversed_winding_rejected':rb==0 and rv<0}
    check(all(controls.values()),'shell negative control failed or first shell already invalid')
    checks['shell_controls']=controls
    throat=[f for n,f in nodes if n.startswith('throat_')]
    if len(throat)<4:
        errors.append('need at least four individually named throat_ pieces to estimate opening')
    else:
        tf=np.concatenate(throat); lo=tf.min(axis=(0,1)); hi=tf.max(axis=(0,1)); center=(lo+hi)/2
        # Inner throat bounds from the four pieces closest to each inner side;
        # a piece crossing the centre invalidates the estimate (fail closed).
        inner=[]
        for axis in (0,1):
            neg=[p[:,:,axis].max() for p in throat if p[:,:,axis].max()<center[axis]]
            pos=[p[:,:,axis].min() for p in throat if p[:,:,axis].min()>center[axis]]
            inner.append((max(neg) if neg else None,min(pos) if pos else None))
        if any(a is None or b is None or b<=a for a,b in inner):
            errors.append('cannot infer open throat rectangle from four side pieces')
        else:
            allfaces=np.concatenate([f for _,f in nodes]); samples=[]
            for u in (.3,.5,.7):
                for v in (.3,.5,.7): samples.append((inner[0][0]+u*(inner[0][1]-inner[0][0]),inner[1][0]+v*(inner[1][1]-inner[1][0])))
            hits=[len(c.heights(allfaces,x,y)) for x,y in samples]
            # Synthetic lid across opening, at a height outside existing geometry.
            x0,x1=inner[0]; y0,y1=inner[1]; z=max(f[:,:,2].max() for _,f in nodes)+1
            lid=np.array([[[x0,y0,z],[x1,y0,z],[x1,y1,z]],[[x0,y0,z],[x1,y1,z],[x0,y1,z]]])
            negative=[len(c.heights(lid,x,y))>0 for x,y in samples]
            checks['passage']={'samples':len(samples),'clear':sum(h==0 for h in hits),'synthetic_lid_detected':sum(negative),'inner_xy':inner,'scope':'vertical full-height rays through throat core, top and outlet'}
            check(all(h==0 for h in hits),'top-to-outlet passage obstructed')
            check(all(negative),'lid control not detected')
            wall_results=[]
            for name,axis,sign in [('wall_north',1,1),('wall_south',1,-1),('wall_east',0,1),('wall_west',0,-1)]:
                matches=[f for n,f in nodes if n==name or n.startswith(name+'_')]
                if not matches: continue
                wall=np.concatenate(matches); z=(wall[:,:,2].min()+wall[:,:,2].max())/2
                hits=wall_hit(wall,axis,center,z); found=bool(np.any(sign*(hits-center[axis])>0))
                absent=wall_hit(np.empty((0,3,3)),axis,center,z)
                wall_results.append({'wall':name,'z':z,'hit':found,'removed_control_rejected':len(absent)==0})
                check(found,'centerline ray misses '+name)
            checks['wall_rays']=wall_results
    return {'passed':not errors,'errors':errors,'checks':checks,'limitations':['Finite 3x3 vertical rays and one horizontal ray per wall, not continuous aperture or structural certification.','Per-node closure assumes individually closed solids; dimensions inferred from separate centered throat side pieces.','Author frame assumes standard Blender-to-glTF Y-up conversion.']}

if __name__=='__main__': sys.exit(c.cli(run))
