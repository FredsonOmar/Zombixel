"""Finite negative-space and surrounding-solid rays on the complete export."""
import sys
import numpy as np
import geometry_common as c

def hits(faces,origin,direction,length):
    origin=np.asarray(origin,float);direction=np.asarray(direction,float)
    e1=faces[:,1]-faces[:,0];e2=faces[:,2]-faces[:,0]
    h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h);ok=np.abs(det)>1e-10
    inv=1/np.where(ok,det,1);s=origin-faces[:,0];u=np.einsum('ij,ij->i',s,h)*inv
    q=np.cross(s,e1);v=q@direction*inv;t=np.einsum('ij,ij->i',e2,q)*inv
    return int(np.count_nonzero(ok&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)&(t<=length)))

def inspect(nodes):
    faces=np.concatenate([f for n,f in nodes]);errors=[];checks={}
    specifications={
        'underframe_rays':[([-1.1,y,z],[1,0,0],2.2) for y in (-.15,0,.15) for z in (.15,.30,.56)],
        'seat_access_rays':[([x,-1,z],[0,1,0],2.) for x in (-.3,0,.3) for z in (.55,.65)],
        'slat_gap_rays':[([x,y,.82],[0,0,-1],.12) for x in (-.3,0,.3) for y in (-.249,-.083,.083,.249)]+[([x,y,.53],[0,0,-1],.1) for x in (-.3,0,.3) for y in (-.69,.69)]}
    for group,samples in specifications.items():
        rows=[]
        for origin,direction,length in samples:
            count=hits(faces,origin,direction,length)
            rows.append({'origin':origin,'direction':direction,'length':length,'hits':count})
            if count:errors.append(group+' blocked at '+str(origin))
        checks[group]=rows
    checks['solid_board_rays']=[]
    for y,origin_z in [(v*.166,.82) for v in range(-2,3)]+[(s*.69+i*.073,.53) for s in (-1,1) for i in (-1,1)]:
        count=hits(faces,[0,y,origin_z],[0,0,-1],.12)
        checks['solid_board_rays'].append({'origin':[0,y,origin_z],'direction':[0,0,-1],'length':.12,'hits':count})
        if count<2:errors.append('missing surrounding board '+str(y))
    return {'passed':not errors,'errors':errors,'checks':checks}

def run(nodes):
    result=inspect(nodes)
    cap=np.array([[[0,-.22,.1],[0,.22,.1],[0,.22,.65]],[[0,-.22,.1],[0,.22,.65],[0,-.22,.65]]])
    blocked=inspect(nodes+[('synthetic_aperture_cap',cap)])
    count=sum(row['hits']>0 for row in blocked['checks']['underframe_rays'])
    result['checks']['cap_control_hits']=count
    if blocked['passed'] or count!=9:result['errors'].append('aperture cap control not rejected')
    result['passed']=not result['errors']
    result['limitations']=['Finite sampled longitudinal underframe, transverse seat-access corridors, slat gaps and surrounding boards. All transformed pieces remain blockers.','No continuous swept clearance, ergonomics, collision, animation or gameplay verification.']
    return result

if __name__=='__main__':sys.exit(c.cli(run))
