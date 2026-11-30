"""Actual top height sequence 3+1+3 and center passage below each tread."""
import sys
import numpy as np
import geometry_common as c


def inspect(nodes):
    f=np.concatenate([v for n,v in nodes]);errors=[];tops=[];clear=[]
    # Record every tread in spatial order; landing is one shared surface.
    xs=(-1,-.7,-.4,0,.4,.7,1);expected=(.18,.36,.54,.72,.54,.36,.18)
    for x,z in zip(xs,expected):
        for y in (-.2,0,.2):
            h=c.heights(f,x,y);hit=float(h.max()) if len(h) else None;tops.append({'xy':[x,y],'expected_z':z,'top':hit})
            if hit is None or abs(hit-z)>1e-5:errors.append('wrong 3+1+3 tread height')
    # No central solid staircase fill: bottom void is a visual authored feature.
    for x,z in ((-1,.08),(-.7,.15),(-.4,.25),(.4,.25),(.7,.15),(1,.08)):
        for y in (-.15,0,.15):
            h=c.heights(f,x,y);below=h[h<z];clear.append({'xy':[x,y],'below_z':z,'hits':below.tolist()})
            if len(below):errors.append('center under tread filled')
    if sum(n.startswith('tread_') for n,v in nodes)!=6 or sum(n=='shared_landing' for n,v in nodes)!=1:errors.append('wrong semantic tread inventory')
    p=f.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
    if not np.allclose(hi-lo,[2.3,.98,1.6],atol=1e-5) or abs(lo[2])>1e-5:errors.append('wrong bounds/floor')
    return {'passed':not errors,'errors':errors,'tread_rays':tops,'under_tread_rays':clear,'tread_sequence_z':expected,'dimensions_m_z_up':(hi-lo).tolist()}


def run(nodes):
    r=inspect(nodes);cap=np.array([[[-1.15,-.2,.05],[1.15,-.2,.05],[1.15,.2,.05]],[[-1.15,-.2,.05],[1.15,.2,.05],[-1.15,.2,.05]]])
    neg={'missing_tread':not inspect([(n,f) for n,f in nodes if n!='tread_l_2'])['passed'],'raised_landing':not inspect([(n,f+[0,0,.06] if n=='shared_landing' else f) for n,f in nodes])['passed'],'filled_center':not inspect(nodes+[('synthetic_fill',cap)])['passed'],'raised_assembly':not inspect([(n,f+[0,0,.03]) for n,f in nodes])['passed']}
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(negative_controls=neg,limitations=['Finite top-height and void samples on whole model, not human traversal, accessibility, gait, gameplay, collision or load certification.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
