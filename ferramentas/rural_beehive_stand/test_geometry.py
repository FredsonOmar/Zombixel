"""Finite actual-triangle entrance, solid surround and clearance checks."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    errors=[];f=np.concatenate([v for n,v in nodes]);entries=[];surround=[];under=[];between=[];solid=[]
    yz=f[:,:,[0,2,1]] # heights() now returns Y for a ray through X/Z.
    for i,x in enumerate((-.88,0,.88)):
        for dx in (-.08,0,.08):
            h=c.heights(yz,x+dx,.725);first=float(h.min()) if len(h) else None
            entries.append({'hive':i,'x':x+dx,'z':.725,'front_y':first})
            if first is None or abs(first+.265)>1e-5:errors.append('entrance not recessed or backing missing')
        for dx,z in ((-.2,.725),(.2,.725),(0,.85)):
            h=c.heights(yz,x+dx,z);first=float(h.min()) if len(h) else None
            surround.append({'hive':i,'x':x+dx,'z':z,'front_y':first})
            if first is None or abs(first+.28)>1e-5:errors.append('entrance surround missing')
        for dx in (-.15,0,.15):
            stack=np.concatenate([v for n,v in nodes if n.startswith(f'hive{i}_')])
            h=c.heights(stack,x+dx,0);solid.append({'hive':i,'x':x+dx,'heights':h.tolist()})
            if len(h)<2 or abs(h.min()-.65)>1e-5 or abs(h.max()-1.35)>1e-5:errors.append('wrong closed stack or landing bounds')
    for x in (-.80,-.40,0,.40,.80):
        for z in (.10,.28,.40):
            h=c.heights(yz,x,z);under.append({'x':x,'z':z,'heights':h.tolist()})
            if len(h):errors.append('understand clearance blocked')
    for x in (-.44,.44):
        for z in (.74,.95,1.15,1.32):
            h=c.heights(yz,x,z);between.append({'x':x,'z':z,'heights':h.tolist()})
            if len(h):errors.append('between hives clearance blocked')
    p=f.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
    if not np.allclose(hi-lo,[2.8,.82,1.35],atol=1e-5) or abs(lo[2])>1e-5:errors.append('wrong bounds or floor')
    return {'passed':not errors,'errors':errors,'entrance_rays':entries,'surround_rays':surround,'under_rays':under,'between_rays':between,'stack_rays':solid,'dimensions_m_z_up':(hi-lo).tolist()}

def run(nodes):
    r=inspect(nodes)
    # A front cap, an under-stand wall and a between-hive wall must be observed.
    def plate(x0,x1,z0,z1):return np.array([[[x0,-.28,z0],[x1,-.28,z0],[x1,-.28,z1]],[[x0,-.28,z0],[x1,-.28,z1],[x0,-.28,z1]]])
    negatives={'entrance_capped':not inspect(nodes+[('synthetic_front_cap',plate(-1.2,1.2,.70,.75))])['passed'],'backing_removed':not inspect([(n,f) for n,f in nodes if n!='hive1_lower_back'])['passed'],'under_blocked':not inspect(nodes+[('synthetic_under_wall',plate(-.9,.9,.05,.45))])['passed'],'between_blocked':not inspect(nodes+[('synthetic_gap_wall',plate(-.5,-.4,.72,1.34))])['passed'],'whole_assembly_raised':not inspect([(n,f+np.array([0,0,.03])) for n,f in nodes])['passed']}
    if not all(negatives.values()):r['errors'].append('negative observer failed')
    r.update(negative_controls=negatives,limitations=['Finite sampled triangles and real closed shallow entrance, not internal comb, animal husbandry, continuous navigation, mechanics or safety certification.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
