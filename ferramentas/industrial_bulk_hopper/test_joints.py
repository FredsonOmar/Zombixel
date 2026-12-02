"""Pairwise convex SAT and sampled named support contacts in exported triangles."""
import itertools
import sys
import types
import numpy as np
import geometry_common as c

def helper():
    # Read-only reuse of the bays SAT implementation; its CLI is never called.
    old=sys.modules.get('test_geometry')
    sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try: return c.load('hopper_joint_sat',c.BAYS/'test_joints.py')
    finally:
        if old is None: del sys.modules['test_geometry']
        else: sys.modules['test_geometry']=old

def opposed_contact(a,b,sat):
    # Keep the actual FLOAT surfaces for contact planes. Quantizing a short
    # sloping end face rotates its normal, amplifying error across the much
    # longer wall. The archived diagnostic distinguishes this observer error
    # from a gap: raw residual 6.42e-8 m versus grid residual 4.84e-5 m.
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    for i,ta in enumerate(a):
        for j,tb in enumerate(b):
            if float(na[i]@nb[j])>-1+1e-6:continue
            if np.max(np.abs((tb-ta[0])@na[i]))>sat.EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[k for k in range(3) if k!=drop]
            if sat.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])>sat.AREA_EPS:return True
    return False

def inspect_contacts(nodes,sat):
    errors=[];contacts=[]
    expected={'wall_':4,'throat_':4,'top_rim_':4,'leg_':4,'footing_':4,'brace_':4,'frame_outrigger_':2}
    for prefix,count in expected.items():
        if sum(n.startswith(prefix) for n,_ in nodes)!=count:errors.append('wrong required piece count: '+prefix)
    requirements=[('leg_',('footing_',)),('leg_',('frame_',)),
                  ('brace_',('leg_',)),('brace_',('frame_',)),
                  ('top_rim_',('wall_',)),('throat_',('wall_',)),
                  ('frame_outrigger_',('wall_',)),('frame_outrigger_',('frame_',))]
    for prefix,targets in requirements:
        for name,a in nodes:
            if not name.startswith(prefix):continue
            touching=[]
            for other,b in nodes:
                if other==name or not other.startswith(targets):continue
                if np.any(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1))) < np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))-sat.EPS):continue
                if opposed_contact(a,b,sat):touching.append(other)
            contacts.append({'node':name,'target_prefixes':targets,'opposed_contact_nodes':touching})
            if not touching:errors.append('no opposed face contact: '+name+' -> '+str(targets))
    ground=[]
    for name,faces in nodes:
        if not name.startswith('footing_'):continue
        z=float(faces[:,:,2].min());ground.append({'node':name,'bottom_z':z})
        if abs(z)>sat.EPS:errors.append('footing not on authored ground: '+name)
    return {'passed':not errors,'errors':errors,'required_contacts':contacts,'ground_contacts':ground}

def run(nodes):
    sat=helper(); errors=[]
    controls=sat.controls()
    report=sat.inspect(nodes)
    if not report['passed']: errors.append('positive-volume or same-facing coplanar intersections detected')
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    if duplicate['passed'] or not duplicate['positive_volume_pairs'] or not duplicate['same_facing_coplanar_overlaps']:
        errors.append('real-mesh duplicate control not detected')
    supports=inspect_contacts(nodes,sat);errors.extend(supports['errors'])
    def remove(prefix):
        name=next(n for n,_ in nodes if n.startswith(prefix))
        return [(n,f) for n,f in nodes if n!=name]
    def elevate(prefix):
        name=next(n for n,_ in nodes if n.startswith(prefix))
        return [(n,f+np.array([0.,0.,.03]) if n==name else f) for n,f in nodes]
    mutations={'missing_footing':remove('footing_'),'raised_leg':elevate('leg_'),
               'raised_wall':elevate('wall_'),'missing_outrigger':remove('frame_outrigger_'),
               'detached_outrigger':elevate('frame_outrigger_')}
    rejected={key:not inspect_contacts(value,sat)['passed'] for key,value in mutations.items()}
    if not all(rejected.values()):errors.append('support mutation control not rejected')
    return {'passed':not errors,'errors':errors,'pairwise':report,**{key:supports[key] for key in ('required_contacts','ground_contacts')},'support_negative_controls':rejected,'synthetic_controls':controls,'real_duplicate_rejected':not duplicate['passed'],'tolerance_m':sat.EPS,'limitations':['SAT requires each named node to be a single convex outward-oriented solid; nonconvex or disconnected nodes are rejected.','Required contact uses coplanar opposed triangle area; edge/point contact and welded parts are not accepted.','No stress, load-bearing, collision, gameplay or rendering certification.']}

if __name__=='__main__': sys.exit(c.cli(run))
