"""Axis-aligned, Z-up source geometry and independent analytical checks.

No Blender dependency or filesystem writes. Dimensions are metres. ``pieces()``
returns named boxes with min/max bounds and material keys; ``box_mesh`` supplies
outward-wound vertices/triangles for builders. ``validate`` checks the supplied
source boxes, not a subsequently exported GLB. Run this file for mutation tests.
"""
from collections import Counter
from itertools import combinations
import json
import math

TOL = 1e-8


def pieces():
    # (name, material, min xyz, max xyz). Arms project toward positive Y.
    raw = [
        ('foundation','concrete',(-.32,-.28,0),(.32,.28,.08)),
        ('footplate','metal',(-.16,-.16,.08),(.16,.16,.10)),
        ('column','metal',(-.09,-.09,.10),(.09,.09,1.30)),
        ('head','metal',(-.32,-.09,1.30),(.32,.09,1.40)),
        ('arm_left','metal',(-.26,.09,1.30),(-.18,.53,1.40)),
        ('arm_right','metal',(.18,.09,1.30),(.26,.53,1.40)),
        ('cap_left','rubber',(-.26,.53,1.30),(-.18,.59,1.40)),
        ('cap_right','rubber',(.18,.53,1.30),(.26,.59,1.40)),
        ('bracket_front','metal',(.09,-.07,.70),(.40,-.03,.74)),
        ('bracket_back','metal',(.09,.03,.70),(.40,.07,.74)),
        ('tray_floor','metal',(.30,-.20,.74),(.58,.20,.76)),
        ('rim_left','metal',(.30,-.20,.76),(.32,.20,.83)),
        ('rim_right','metal',(.56,-.20,.76),(.58,.20,.83)),
        ('rim_front','metal',(.32,-.20,.76),(.56,-.18,.83)),
        ('rim_back','metal',(.32,.18,.76),(.56,.20,.83)),
    ]
    return [{'name':n, 'material':m, 'min':list(lo), 'max':list(hi)} for n,m,lo,hi in raw]


def box_mesh(box):
    x,y,z=box['min']; X,Y,Z=box['max']
    vertices=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),
              (x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),
           (0,1,5),(0,5,4),(1,2,6),(1,6,5),
           (2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return vertices, faces


def _mesh_ok(box):
    v, f = box_mesh(box)
    edges=Counter(); directed=Counter(); volume=0.0
    for a,b,c in f:
        p,q,r=v[a],v[b],v[c]
        cross=((q[1]*r[2]-q[2]*r[1]),(q[2]*r[0]-q[0]*r[2]),(q[0]*r[1]-q[1]*r[0]))
        volume+=sum(p[i]*cross[i] for i in range(3))/6
        for u,w in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((u,w)))]+=1; directed[(u,w)]+=1
    expected=math.prod(box['max'][i]-box['min'][i] for i in range(3))
    return (len(v)==8 and len(f)==12 and all(n==2 for n in edges.values())
            and all(directed[(b,a)]==n for (a,b),n in directed.items())
            and abs(volume-expected)<=max(TOL,expected*1e-8) and volume>0)


# Each tuple: supported piece, supporting piece, normal axis. Expected contact
# rectangles are derived from original design, not from the candidate under test.
JOINTS=[('footplate','foundation',2),('column','footplate',2),('head','column',2),
        ('arm_left','head',1),('arm_right','head',1),
        ('cap_left','arm_left',1),('cap_right','arm_right',1),
        ('bracket_front','column',0),('bracket_back','column',0),
        ('tray_floor','bracket_front',2),('tray_floor','bracket_back',2),
        ('rim_left','tray_floor',2),('rim_right','tray_floor',2),
        ('rim_front','tray_floor',2),('rim_back','tray_floor',2),
        ('rim_front','rim_left',0),('rim_front','rim_right',0),
        ('rim_back','rim_left',0),('rim_back','rim_right',0)]


def _joint(a,b,axis,refa,refb):
    # Require the same opposed faces and complete original interface rectangle.
    # Sign is established from the reference design, not candidate placement.
    positive=abs(refa['min'][axis]-refb['max'][axis])<TOL
    separation=(a['min'][axis]-b['max'][axis]) if positive else (b['min'][axis]-a['max'][axis])
    if abs(separation)>TOL: return False
    for d in range(3):
        if d==axis: continue
        lo=max(refa['min'][d],refb['min'][d]); hi=min(refa['max'][d],refb['max'][d])
        if hi-lo<=TOL or max(a['min'][d],b['min'][d])>lo+TOL or min(a['max'][d],b['max'][d])<hi-TOL:
            return False
    return True


def validate(candidate):
    """Return structured source-box proof; mutations must be supplied explicitly.

    Checks exact role count, finite positive boxes, closed outward shells, all-pair
    positive-volume exclusion, same-facing coplanar area exclusion, exact specified
    contact rectangles, floor datum, and an empty interior tray prism. Touching
    opposite faces are allowed only at listed joints (edge contacts are ignored).
    """
    errors=[]; reference={p['name']:p for p in pieces()}; by={}
    for p in candidate:
        name=p.get('name')
        if name in by: errors.append('duplicate name: '+str(name))
        by[name]=p
    if set(by)!=set(reference): errors.append('role set mismatch')
    valid=[]
    for name,p in by.items():
        try:
            lo=p['min']; hi=p['max']
            if len(lo)!=3 or len(hi)!=3 or not all(math.isfinite(float(x)) for x in list(lo)+list(hi)) or any(hi[i]-lo[i]<=TOL for i in range(3)):
                raise ValueError('invalid bounds')
            if not _mesh_ok(p): raise ValueError('mesh not closed/outward')
            valid.append(p)
        except (KeyError,TypeError,ValueError,IndexError) as exc:
            errors.append(str(name)+': '+str(exc))
    allowed={frozenset((a,b)) for a,b,_ in JOINTS}
    for a,b in combinations(valid,2):
        overlap=[min(a['max'][i],b['max'][i])-max(a['min'][i],b['min'][i]) for i in range(3)]
        label=a['name']+'/'+b['name']
        if all(x>TOL for x in overlap): errors.append('positive volume: '+label)
        for axis in range(3):
            other=[i for i in range(3) if i!=axis]
            if all(overlap[i]>TOL for i in other):
                if any(abs(a[side][axis]-b[side][axis])<=TOL for side in ('min','max')):
                    errors.append('same-facing coplanar: '+label)
                opposed=abs(a['min'][axis]-b['max'][axis])<=TOL or abs(b['min'][axis]-a['max'][axis])<=TOL
                if opposed and frozenset((a['name'],b['name'])) not in allowed:
                    errors.append('unexpected face contact: '+label)
    for a,b,axis in JOINTS:
        if a not in by or b not in by or by[a] not in valid or by[b] not in valid or not _joint(by[a],by[b],axis,reference[a],reference[b]):
            errors.append('missing/full-coverage joint: '+a+'/'+b)
    if 'foundation' not in by or abs(by['foundation']['min'][2])>TOL: errors.append('foundation off ground datum')
    # Empty usable cavity, excluding the floor and rim, including overhead occlusion
    # through the rim height. Any other piece occupying positive volume is forbidden.
    cavity_lo=(.32,-.18,.76); cavity_hi=(.56,.18,.83)
    for p in valid:
        if all(min(p['max'][i],cavity_hi[i])-max(p['min'][i],cavity_lo[i])>TOL for i in range(3)):
            errors.append('tray cavity obstructed: '+p['name'])
    return {'passed':not errors,'errors':errors,'pieces':len(candidate),'joints':len(JOINTS),
            'tolerance_m':TOL,'scope':'analytic source boxes, not exported mesh or physical certification'}


def self_test():
    import copy
    base=pieces(); report={'baseline':validate(base),'negative_controls':{}}
    def mutate(label, func):
        p=copy.deepcopy(base); func(p); result=validate(p)
        expected = ('missing/full-coverage joint: '+label[len('separate '):]) if label.startswith('separate ') else None
        report['negative_controls'][label]={'rejected':not result['passed'] and (expected is None or expected in result['errors']),'errors':result['errors']}
    def get(p,n): return next(x for x in p if x['name']==n)
    def shift(p,n,axis,amount):
        x=get(p,n); x['min'][axis]+=amount; x['max'][axis]+=amount
    mutate('duplicate solid',lambda p:p.append(dict(get(p,'column'),name='duplicate')))
    mutate('partial same-facing overlap',lambda p:shift(p,'arm_left',1,-.01))
    mutate('missing foundation',lambda p:p.remove(get(p,'foundation')))
    mutate('whole assembly raised',lambda p:[shift(p,x['name'],2,.01) for x in p])
    mutate('column lifted',lambda p:shift(p,'column',2,.01))
    mutate('column buried',lambda p:shift(p,'column',2,-.01))
    mutate('column coverage lost',lambda p:shift(p,'column',0,.01))
    for a,b,axis in JOINTS:
        ref={x['name']:x for x in base}; sign=1 if abs(ref[a]['min'][axis]-ref[b]['max'][axis])<TOL else -1
        mutate('separate '+a+'/'+b,lambda p,a=a,axis=axis,sign=sign:shift(p,a,axis,.01*sign))
    mutate('missing rim',lambda p:p.remove(get(p,'rim_back')))
    mutate('missing cap',lambda p:p.remove(get(p,'cap_left')))
    mutate('tray blocked',lambda p:p.append({'name':'blocker','material':'metal','min':[.35,-.05,.76],'max':[.40,.05,.81]}))
    report['passed']=report['baseline']['passed'] and all(x['rejected'] for x in report['negative_controls'].values())
    return report


if __name__=='__main__':
    import sys
    result=self_test(); print(json.dumps(result,indent=2)); sys.exit(0 if result['passed'] else 1)
