"""Transformed ground/profile and four closed recesses, finite triangle rays."""
import sys
import numpy as np
import geometry_common as c

def distances(faces,origin,direction,length):
    origin=np.asarray(origin,float);direction=np.asarray(direction,float)
    e1=faces[:,1]-faces[:,0];e2=faces[:,2]-faces[:,0]
    h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h);ok=np.abs(det)>1e-10
    inv=1/np.where(ok,det,1);s=origin-faces[:,0];u=np.einsum('ij,ij->i',s,h)*inv
    q=np.cross(s,e1);v=q@direction*inv;t=np.einsum('ij,ij->i',e2,q)*inv
    return t[ok&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)&(t<=length)]

def inspect(nodes):
    faces=np.concatenate([f for n,f in nodes]);errors=[];checks={'ground':[],'profile':[],'top_recess':[],'end_recess':[],'solid_surround':[]}
    for x in (-1.3,-.5,0,.5,1.3):
        for y in (-.22,0,.22):
            hits=c.heights(faces,x,y);z=float(min(hits)) if len(hits) else None
            checks['ground'].append({'xy':[x,y],'z':z})
            if z is None or abs(z)>1e-5:errors.append('floating/missing ground')
    for z,width in ((.06,.325),(.23,.28),(.50,.191129032258),(.78,.1396)):
        hits=distances(faces,[0,-.5,z],[0,1,0],1.0);y=-.5+float(min(hits)) if len(hits) else None
        checks['profile'].append({'origin':[0,-.5,z],'direction':[0,1,0],'length':1.,'first_y':y,'expected_y':-width})
        if y is None or abs(y+width)>1e-5:errors.append('incorrect sloping silhouette profile')
    for x in (-.9,.9):
        for dx,dy in ((0,0),(-.05,.025),(.05,-.025)):
            o=[x+dx,dy,1.0];hits=distances(faces,o,[0,0,-1],.3);z=1-float(min(hits)) if len(hits) else None
            checks['top_recess'].append({'origin':o,'direction':[0,0,-1],'length':.3,'z':z,'expected_z':.845})
            if z is None or abs(z-.845)>1e-5:errors.append('top recess missing/capped/unclosed')
    for side in (-1,1):
        for y,z in ((0,.38),(.035,.35),(-.035,.41)):
            o=[side*1.6,y,z];hits=distances(faces,o,[-side,0,0],.3);x=side*(1.6-float(min(hits))) if len(hits) else None
            checks['end_recess'].append({'origin':o,'direction':[-side,0,0],'length':.3,'x':x,'expected_x':side*1.445})
            if x is None or abs(x-side*1.445)>1e-5:errors.append('end recess missing/capped/unclosed')
    for x,y in ((0,0),(-.9,.10),(.9,.10)):
        hits=c.heights(faces,x,y);z=float(max(hits)) if len(hits) else None
        checks['solid_surround'].append({'xy':[x,y],'z':z})
        if z is None or abs(z-.9)>1e-5:errors.append('top surrounding solid missing')
    return {'passed':not errors,'errors':errors,'checks':checks}

def run(nodes):
    result=inspect(nodes);top=np.array([[[-1.2,-.12,.9],[1.2,-.12,.9],[1.2,.12,.9]],[[-1.2,-.12,.9],[1.2,.12,.9],[-1.2,.12,.9]]])
    capped=inspect(nodes+[('synthetic_top_cover',top)])
    top_rejected=not capped['passed'] and all(abs(r['z']-.9)<1e-5 for r in capped['checks']['top_recess'])
    caps=[]
    for side in (-1,1):
        x=side*1.5;caps.append(('synthetic_end_cover_'+str(side),np.array([[[x,-.09,.30],[x,.09,.30],[x,.09,.46]],[[x,-.09,.30],[x,.09,.46],[x,-.09,.46]]])))
    ends=inspect(nodes+caps);end_rejected=not ends['passed'] and all(abs(abs(r['x'])-1.5)<1e-5 for r in ends['checks']['end_recess'])
    raised=inspect([(n,f+np.array([0,0,.03])) for n,f in nodes]);controls={'top_covers':top_rejected,'end_covers':end_rejected,'whole_assembly_floating':not raised['passed']}
    if not all(controls.values()):result['errors'].append('negative geometric control failed')
    result.update(negative_controls=controls,limitations=['15 ground rays, four silhouette samples, six top and six end recess rays plus three solid-surround rays. Entire assembly remains possible blocker.','Finite support and recess evidence, not watertightness, human clearance, highway/impact/collision certification or gameplay.'])
    result['passed']=not result['errors'];return result
if __name__=='__main__':sys.exit(c.cli(run))
