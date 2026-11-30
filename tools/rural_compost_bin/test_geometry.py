"""Finite full-assembly rays for ventilation, slats and empty open cell."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    f=np.concatenate([v for n,v in nodes]);errors=[];empty=[];front=[];vent=[];slats=[];retainers=[]
    # heights() returns Z; permutations below return Y and X respectively.
    through_y=f[:,:,[0,2,1]];through_x=f[:,:,[1,2,0]]
    for x in (-.5,-.25,0,.25,.5):
        for y in (-.4,-.2,0,.2,.4):
            h=c.heights(f,x,y);empty.append({'xy':[x,y],'hits':h.tolist()})
            if len(h):errors.append('open empty cell contains floor/lid/filler')
    for z in (.5,.8,1.1):
        for x in (-.45,0,.45):
            h=c.heights(through_y,x,z);forward=h[h<0];front.append({'x':x,'z':z,'front_hits':forward.tolist()})
            if len(forward):errors.append('front access blocked')
    for z in (.30,.52,.74,.96):
        for x in (-.45,0,.45):
            h=c.heights(through_y,x,z);rear=h[h>0];vent.append({'wall':'rear','horizontal':x,'z':z,'hits':rear.tolist()})
            if len(rear):errors.append('rear vent blocked')
        for y in (-.4,0,.4):
            h=c.heights(through_x,y,z);vent.append({'wall':'both_sides','horizontal':y,'z':z,'hits':h.tolist()})
            if len(h):errors.append('side vent blocked')
    for z in (.19,.41,.63,.85,1.07):
        for x in (-.45,0,.45):
            h=c.heights(through_y,x,z);rear=h[h>0];slats.append({'wall':'rear','horizontal':x,'z':z,'hits':rear.tolist()})
            if len(rear)<2 or abs(rear.min()-.57)>1e-5 or abs(rear.max()-.64)>1e-5:errors.append('rear slat missing or wrong')
        for y in (-.4,0,.4):
            h=c.heights(through_x,y,z);slats.append({'wall':'both_sides','horizontal':y,'z':z,'hits':h.tolist()})
            if len(h)<4 or abs(h.min()+.74)>1e-5 or abs(h.max()-.74)>1e-5:errors.append('side slats missing or wrong')
    for z in (.19,.33):
        for x in (-.45,0,.45):
            h=c.heights(through_y,x,z);h=h[h<0];retainers.append({'x':x,'z':z,'hits':h.tolist()})
            if len(h)<2 or abs(h.min()+.64)>1e-5 or abs(h.max()+.57)>1e-5:errors.append('front retainer missing or wrong')
    p=f.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
    if not np.allclose(hi-lo,[1.5,1.3,1.25],atol=1e-5) or abs(lo[2])>1e-5:errors.append('wrong bounds/floor')
    return {'passed':not errors,'errors':errors,'empty_cell_rays':empty,'front_rays':front,'vent_rays':vent,'slat_rays':slats,'retainer_rays':retainers,'dimensions_m_z_up':(hi-lo).tolist()}

def run(nodes):
    r=inspect(nodes)
    lid=np.array([[[-.6,-.5,1.1],[.6,-.5,1.1],[.6,.5,1.1]],[[-.6,-.5,1.1],[.6,.5,1.1],[-.6,.5,1.1]]])
    wall=np.array([[[-.6,-.6,.4],[.6,-.6,.4],[.6,-.6,1.2]],[[-.6,-.6,.4],[.6,-.6,1.2],[-.6,-.6,1.2]]])
    rear=np.array([[[-.6,.6,.25],[.6,.6,.25],[.6,.6,1.1]],[[-.6,.6,.25],[.6,.6,1.1],[-.6,.6,1.1]]])
    neg={'lid':not inspect(nodes+[('synthetic_lid',lid)])['passed'],'floor':not inspect(nodes+[('synthetic_floor',lid-np.array([0,0,1.05]))])['passed'],'front_blocked':not inspect(nodes+[('synthetic_front',wall)])['passed'],'rear_vent_blocked':not inspect(nodes+[('synthetic_rear',rear)])['passed'],'missing_slat':not inspect([(n,f) for n,f in nodes if n!='rear_slat_2'])['passed'],'missing_retainer':not inspect([(n,f) for n,f in nodes if n!='front_retainer_1'])['passed'],'whole_assembly_raised':not inspect([(n,f+np.array([0,0,.03])) for n,f in nodes])['passed']}
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(negative_controls=neg,limitations=['Finite full-assembly rays; rear ventilation checks use forward half-rays from the empty cell to avoid intentional low front retainers. Not composting function/continuous ventilation/navigation/engineering certification.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
