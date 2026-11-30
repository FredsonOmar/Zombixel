"""Sample all three open bays and the solid bars/posts from exported triangles."""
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
    faces=np.concatenate([f for n,f in nodes]);errors=[];checks={'bay_rays':[],'bar_rays':[],'post_rays':[],'bar_profiles':[]}
    by_name=dict(nodes)
    for i,(center,height) in enumerate(zip((-1.5,0,1.5),(1.2,1.8,2.4))):
        bar=by_name.get('bar_%d'%i)
        if bar is None:errors.append('missing bar '+str(i));continue
        lo=bar.min(axis=(0,1));hi=bar.max(axis=(0,1));measured=float((lo[2]+hi[2])/2)
        checks['bar_profiles'].append({'bar':i,'center_z':measured,'radius_z':float((hi[2]-lo[2])/2)})
        if abs(measured-height)>1e-5 or abs((hi[2]-lo[2])-.05)>1e-5:errors.append('bar profile '+str(i))
        for x in (center-.32,center,center+.32):
            for z in (height*.25,height*.5,height*.75):
                origin=[x,-.35,z];count=hits(faces,origin,[0,1,0],.7)
                checks['bay_rays'].append({'bay':i,'origin':origin,'direction':[0,1,0],'length':.7,'hits':count})
                if count:errors.append('bay blocked '+str(origin))
            origin=[x,-.35,height];count=hits(faces,origin,[0,1,0],.7)
            checks['bar_rays'].append({'bar':i,'origin':origin,'direction':[0,1,0],'length':.7,'hits':count})
            if count<2:errors.append('missing surrounding bar '+str(i))
    for x in (-2.25,-.75,.75,2.25):
        origin=[x,-.35,.6];count=hits(faces,origin,[0,1,0],.7)
        checks['post_rays'].append({'origin':origin,'direction':[0,1,0],'length':.7,'hits':count})
        if count<2:errors.append('missing post at '+str(x))
    return {'passed':not errors,'errors':errors,'checks':checks}

def run(nodes):
    result=inspect(nodes);caps=[]
    for i,(center,height) in enumerate(zip((-1.5,0,1.5),(1.2,1.8,2.4))):
        lo=center-.5;hi=center+.5;zlo=.15;zhi=height-.08
        cap=np.array([[[lo,0,zlo],[hi,0,zlo],[hi,0,zhi]],[[lo,0,zlo],[hi,0,zhi],[lo,0,zhi]]])
        caps.append(('synthetic_bay_cap_%d'%i,cap))
    blocked=inspect(nodes+caps);count=sum(row['hits']>0 for row in blocked['checks']['bay_rays'])
    result['checks']['cap_control_hits']=count
    if blocked['passed'] or count!=27:result['errors'].append('bay cap control not rejected')
    result['passed']=not result['errors'];result['limitations']=['27 finite rays in three bay interiors, nine positive bar rays/four positive post rays; all transformed pieces remain blockers.','No human swept-envelope clearance, safety, load rating, sports mechanics, physics, engine or gameplay verification.']
    return result

if __name__=='__main__':sys.exit(c.cli(run))
