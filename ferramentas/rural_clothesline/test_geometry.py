"""Finite complete-assembly rays for four taut cords and clear intervals."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    f=np.concatenate([v for n,v in nodes]);errors=[];cords=[];gaps=[];under=[]
    # Exclude the actual footing footprint |X|>=1.44 from the open corridor.
    for x in (-1.3,-.75,0,.75,1.3):
        for j,y in enumerate((-.51,-.17,.17,.51)):
            h=c.heights(f,x,y);cords.append({'cord':j,'xy':[x,y],'heights':h.tolist()})
            if len(h)<2 or abs(h.min()-2.134)>1e-5 or abs(h.max()-2.146)>1e-5:errors.append('missing/malformed taut cord')
        for y in (-.34,0,.34):
            h=c.heights(f,x,y);gaps.append({'xy':[x,y],'heights':h.tolist()})
            if len(h):errors.append('blocked cord interval')
    # Rotate axis order for horizontal Y-directed rays below and across cords.
    side=f[:,:,[0,2,1]]
    for x in (-1.3,-.75,0,.75,1.3):
        for z in (.1,.5,1,1.5,2):
            h=c.heights(side,x,z);under.append({'x':x,'z':z,'heights':h.tolist()})
            if len(h):errors.append('under-line corridor blocked')
    p=f.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
    if not np.allclose(hi-lo,[3.6,1.4,2.2],atol=1e-5) or abs(lo[2])>1e-5:errors.append('wrong bounds or floor')
    return {'passed':not errors,'errors':errors,'cord_rays':cords,'gap_rays':gaps,'under_rays':under,'dimensions_m_z_up':(hi-lo).tolist()}

def run(nodes):
    r=inspect(nodes)
    sheet=np.array([[[-1.5,-.6,2.14],[1.5,-.6,2.14],[1.5,.6,2.14]],[[-1.5,-.6,2.14],[1.5,.6,2.14],[-1.5,.6,2.14]]])
    wall=np.array([[[-1.5,0,.2],[1.5,0,.2],[1.5,0,2]],[[-1.5,0,.2],[1.5,0,2],[-1.5,0,2]]])
    negative={'missing_cord':not inspect([(n,f) for n,f in nodes if n!='cord1'])['passed'],'raised_cord':not inspect([(n,f+np.array([0,0,.03]) if n=='cord2' else f) for n,f in nodes])['passed'],'sheet_filled':not inspect(nodes+[('synthetic_sheet',sheet)])['passed'],'under_blocked':not inspect(nodes+[('synthetic_wall',wall)])['passed'],'whole_assembly_raised':not inspect([(n,f+np.array([0,0,.03])) for n,f in nodes])['passed']}
    if not all(negative.values()):r['errors'].append('negative observer failed')
    r.update(negative_controls=negative,limitations=['Finite ray samples of the complete exported assembly, not continuous navigation, cloth/tension simulation, load/safety or physics certification.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
