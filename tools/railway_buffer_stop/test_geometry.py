"""Finite rays through actual full buffer-stop triangular apertures."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    errors=[];checks={};faces=np.concatenate([f for _,f in nodes])
    # All objects remain eligible blockers. Rays run across both mirrored frames
    # along X through a frozen interior region of the open A shapes in Y/Z.
    apertures=[]
    for z in (.65,.85,1.05):
        for y in (-.12,0,.12):
            xs=c.heights(faces[:,:,[1,2,0]],y,z)
            hit=xs[(xs>-1.3)&(xs<1.3)]
            apertures.append({'origin':[-1.3,y,z],'direction':[1,0,0],'length':2.6,'hits':len(hit)})
    if any(row['hits'] for row in apertures):errors.append('A-frame aperture blocked')
    checks['aperture_rays']=apertures
    # Find solid lower front legs at the same height to prove rays are on-model.
    solids=[]
    for y,z in ((-.68,.55),(.68,.55),(-.45,.9),(.45,.9)):
        xs=c.heights(faces[:,:,[1,2,0]],y,z)
        solids.append({'y':y,'z':z,'hits':len(xs)})
    if not all(row['hits']>=4 for row in solids):errors.append('missing frame boundary geometry')
    checks['solid_frame_rays']=solids
    lid=np.array([[[0,-.4,.5],[0,.4,.5],[0,.4,1.2]],[[0,-.4,.5],[0,.4,1.2],[0,-.4,1.2]]])
    capped=np.concatenate((faces,lid));blocked=[]
    for ray in apertures:
        _,y,z=ray['origin'];xs=c.heights(capped[:,:,[1,2,0]],y,z)
        blocked.append(bool(np.any((xs>-1.3)&(xs<1.3))))
    checks['cap_control_hits']=sum(blocked)
    if not all(blocked):errors.append('synthetic cap not detected')
    dims=faces.max(axis=(0,1))-faces.min(axis=(0,1));checks['dimensions_author_xyz']=dims.tolist()
    if not np.all(np.abs(dims-[2.25,2.15,1.80])<.05):errors.append('design envelope mismatch')
    return {'passed':not errors,'errors':errors,'checks':checks,'limitations':['Nine horizontal rays through both A-frame interiors, not continuous clearance/railway safety certification.','Authored dimensions are artistic proposals, not a required track gauge or commercial fit.']}

if __name__=='__main__':sys.exit(c.cli(inspect))
