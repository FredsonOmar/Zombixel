"""Strict convex joints and explicit support graph for the exported shelter."""
import sys,types
import numpy as np
import geometry_common as c

def helper():
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:return c.load('shelter_sat',c.BAYS/'test_joints.py')
    finally:
        if old is None:del sys.modules['test_geometry']
        else:sys.modules['test_geometry']=old

def contact(a,b,sat):
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    for i,ta in enumerate(a):
        for j,tb in enumerate(b):
            if float(na[i]@nb[j])>-1+1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>sat.EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[k for k in range(3) if k!=drop]
            if sat.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])>sat.AREA_EPS:return True
    return False

def inspect(nodes,sat):
    errors=[];contacts=[];d=dict(nodes)
    requirements=[('post_',('pad_',)),('post_',('header_',)),('runner_',('post_',)),
                  ('joist_',('runner_',)),('deck_',('joist_',)),('rear_batten_',('post_',)),
                  ('side_batten_',('post_',)),('rafter_',('header_',)),('roof',('rafter_',)),
                  ('gutter_bottom',('gutter_back',)),('gutter_back',('roof',)),('gutter_lip',('gutter_bottom',)),('front_flashing',('roof',))]
    for prefix,targets in requirements:
        subjects=[(n,f) for n,f in nodes if n.startswith(prefix)]
        if not subjects:errors.append('missing support group '+prefix)
        for name,a in subjects:
            hits=[]
            for other,b in nodes:
                if other==name or not other.startswith(targets):continue
                if np.any(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))<np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))-sat.EPS):continue
                if contact(a,b,sat):hits.append(other)
            contacts.append({'node':name,'targets':targets,'touching':hits})
            needed=2 if prefix in ('runner_','joist_','rear_batten_','side_batten_','rafter_') else 1
            if len(hits)<needed:errors.append('unsupported '+name+' -> '+str(targets))
    ground=[]
    for name,f in nodes:
        if name.startswith('pad_'):
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in (lo[0]+.1,hi[0]-.1):
                for y in (lo[1]+.1,hi[1]-.1):
                    zs=c.heights(f,x,y);z=float(min(zs)) if len(zs) else None
                    ground.append({'pad':name,'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('pad off ground '+name)
    return {'passed':not errors,'errors':errors,'required_contacts':contacts,'ground_samples':ground}

def run(nodes):
    sat=helper();report=inspect(nodes,sat);pairs=sat.inspect(nodes)
    if not pairs['passed']:report['errors'].append('positive-volume or same-facing coplanar overlap')
    controls={}
    for key,prefix,delta,remove in [('raised_post','post_en',[0,0,.03],False),('roof_detached','roof',[0,0,.03],False),('missing_pad','pad_en',None,True)]:
        mutation=[(n,f+np.array(delta) if n==prefix and delta else f) for n,f in nodes if not(remove and n==prefix)]
        controls[key]=not inspect(mutation,sat)['passed']
    if not all(controls.values()):report['errors'].append('support control not rejected')
    report.update(pairwise=pairs,negative_controls=controls,synthetic_controls=sat.controls(),tolerance_m=sat.EPS)
    report['passed']=not report['errors'];return report

if __name__=='__main__':sys.exit(c.cli(run))
