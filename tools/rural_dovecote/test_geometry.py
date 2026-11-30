"""Four actual closed shallow openings, landing ledges and pitched roof rays."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    f=np.concatenate([v for n,v in nodes]);through_y=f[:,:,[0,2,1]];errors=[];openings=[];surround=[];ledges=[];roof=[]
    for side,sign in (('front',-1),('rear',1)):
        for x in (-.2,.2):
            for dx in (-.06,0,.06):
                for z in (1.83,1.94,2.05):
                    h=c.heights(through_y,x+dx,z);y=float(h.min() if sign<0 else h.max()) if len(h) else None
                    openings.append({'face':side,'x':x+dx,'z':z,'y':y})
                    if y is None or abs(y-sign*.32)>1e-5:errors.append('opening missing, capped or backing absent')
            for dx in (-.06,0,.06):
                y=sign*.44;h=c.heights(f,x+dx,y);ledges.append({'face':side,'x':x+dx,'y':y,'hits':h.tolist()})
                # Roof overhang lies above the landing; isolate its expected low interval.
                low=h[h<2];
                if len(low)<2 or abs(low.min()-1.74)>1e-5 or abs(low.max()-1.78)>1e-5:errors.append('landing ledge missing')
        for x,z in ((-.35,1.94),(0,1.94),(.35,1.94),(-.2,1.65),(.2,2.2)):
            h=c.heights(through_y,x,z);y=float(h.min() if sign<0 else h.max()) if len(h) else None
            surround.append({'face':side,'x':x,'z':z,'y':y})
            if y is None or abs(y-sign*.38)>1e-5:errors.append('solid opening surround missing')
    for x in (-.55,-.40,-.20,.20,.40,.55):
        for y in (-.45,0,.45):
            h=c.heights(f,x,y);z=float(h.max()) if len(h) else None;roof.append({'xy':[x,y],'z':z})
            if z is None or abs(z-(2.66-.5*abs(x)))>1e-5:errors.append('pitched roof missing or wrong slope')
    p=f.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
    if not np.allclose(hi-lo,[1.2,1,2.66],atol=1e-5) or abs(lo[2])>1e-5:errors.append('wrong bounds/floor')
    return {'passed':not errors,'errors':errors,'opening_rays':openings,'surround_rays':surround,'landing_rays':ledges,'roof_rays':roof,'dimensions_m_z_up':(hi-lo).tolist()}

def run(nodes):
    r=inspect(nodes)
    cap=np.array([[[-.3,-.38,1.78],[-.1,-.38,1.78],[-.1,-.38,2.1]],[[-.3,-.38,1.78],[-.1,-.38,2.1],[-.3,-.38,2.1]]])
    neg={'opening_capped':not inspect(nodes+[('synthetic_cap',cap)])['passed'],'missing_core':not inspect([(n,f) for n,f in nodes if n!='house_core'])['passed'],'missing_landing':not inspect([(n,f) for n,f in nodes if n!='front_landing_0'])['passed'],'missing_roof':not inspect([(n,f) for n,f in nodes if n!='roof_right'])['passed'],'assembly_raised':not inspect([(n,f+[0,0,.03]) for n,f in nodes])['passed']}
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(negative_controls=neg,limitations=['Finite full-assembly rays prove four shallow closed recesses, not functional nest chambers or animal husbandry. Roof slope samples do not certify weatherproofness.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
