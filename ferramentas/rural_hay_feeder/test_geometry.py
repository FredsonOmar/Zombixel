"""Finite sampled V cradle, open top, empty slots and solid bottom checks."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    errors=[];all_faces=np.concatenate([f for n,f in nodes]);gaps=[];slats=[];center=[]
    for s in (-1,1):
        for i in range(12):
            x=-.99+i*.17+.05;y=s*.30;h=c.heights(all_faces,x,y)
            sample={'side':s,'slat':i,'xy':[x,y],'heights':h.tolist()};slats.append(sample)
            if len(h)<2 or h.min()<.80 or h.max()>.91 or h.max()-h.min()<.04:errors.append('missing or malformed inclined slat')
        for i in range(11):
            x=-.99+i*.17+.135;y=s*.30;h=c.heights(all_faces,x,y)
            gaps.append({'side':s,'slot':i,'xy':[x,y],'heights':h.tolist()})
            if len(h):errors.append('closed inter-slat gap')
    for x in (-.9,-.45,0,.45,.9):
        for y in (-.08,0,.08):
            h=c.heights(all_faces,x,y);center.append({'xy':[x,y],'heights':h.tolist()})
            if len(h)<2 or abs(h.min()-.48)>1e-5 or abs(h.max()-.56)>1e-5:errors.append('missing solid bottom or obstructed open top')
    p=all_faces.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
    if not np.allclose(hi-lo,[2.32,1.10,1.40],atol=1e-5) or abs(lo[2])>1e-5:errors.append('wrong bounds or floor')
    return {'passed':not errors,'errors':errors,'slat_rays':slats,'gap_rays':gaps,'bottom_open_top_rays':center,'dimensions_m_z_up':(hi-lo).tolist()}

def run(nodes):
    result=inspect(nodes)
    lid=np.array([[[-1,-.4,1.15],[1,-.4,1.15],[1,.4,1.15]],[[-1,-.4,1.15],[1,.4,1.15],[-1,.4,1.15]]])
    negatives={'missing_base':not inspect([(n,f) for n,f in nodes if n!='tabua_inferior'])['passed'],'missing_slat':not inspect([(n,f) for n,f in nodes if n!='ripa_1_05'])['passed'],'closed_top':not inspect(nodes+[('synthetic_lid',lid)])['passed'],'closed_slots':not inspect(nodes+[('synthetic_filled_gaps',lid-np.array([0,0,.30]))])['passed']}
    if not all(negatives.values()):result['errors'].append('negative geometry observer failed')
    result.update(negative_controls=negatives,limitations=['Finite sampled empty cradle/top and slots, not comprehensive geometric/safety/collision certification.'])
    result['passed']=not result['errors'];return result

if __name__=='__main__':sys.exit(c.cli(run))
