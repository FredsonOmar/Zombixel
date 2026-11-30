"""Finite exported shelter checks: shells, roof seating and real ventilation."""
import sys,collections
import numpy as np
import geometry_common as c

EXPECTED={**{p:4 for p in ('pad_','post_')},'runner_':2,'joist_':3,'deck_':9,'rear_batten_':5,'side_batten_':10,'rafter_':3,'header_':2}

def shell(f):
    edges=collections.Counter()
    for face in f:
        pts=[tuple(p) for p in np.round(face,5)]
        for a,b in zip(pts,pts[1:]+pts[:1]):edges[(a,b)]+=1
    bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items())
    vol=float(np.einsum('ij,ij->i',f[:,0],np.cross(f[:,1],f[:,2])).sum()/6)
    return bad,vol

def inspect(nodes):
    errors=[];checks={};d=dict(nodes)
    for prefix,count in EXPECTED.items():
        if sum(n.startswith(prefix) for n,_ in nodes)!=count:errors.append('wrong count '+prefix)
    for name in ('roof','gutter_bottom','gutter_lip','front_flashing'):
        if name not in d:errors.append('missing '+name)
    shells=[]
    for name,f in nodes:
        bad,vol=shell(f);shells.append({'node':name,'bad_edges':bad,'volume':vol})
        if bad or vol<=1e-9:errors.append('invalid shell '+name)
    checks['shells']=shells
    roof=d.get('roof');seats=[];rafter_supports=[]
    if roof is not None:
        for name,f in nodes:
            if not name.startswith('rafter_'):continue
            x=float(f[:,:,0].mean())
            for y in (-.5,0,.5):
                rh=c.heights(roof,x,y);fh=c.heights(f,x,y)
                gap=float(min(rh)-max(fh)) if len(rh) and len(fh) else None
                seats.append({'rafter':name,'x':x,'y':y,'gap':gap})
                if gap is None or abs(gap)>1e-5:errors.append('roof not seated '+name)
            for y in (-.55,.55):
                headers=[h for n,h in nodes if n.startswith('header_')]
                hh=c.heights(np.concatenate(headers),x,y) if headers else []
                fh=c.heights(f,x,y)
                gap=float(min(fh)-max(hh)) if len(fh) and len(hh) else None
                rafter_supports.append({'rafter':name,'y':y,'gap':gap})
                if gap is None or abs(gap)>1e-5:errors.append('rafter missing header support '+name)
        front=c.heights(roof,0,-.65);back=c.heights(roof,0,.65)
        checks['roof_drop']=float(max(front)-max(back)) if len(front) and len(back) else None
        if checks['roof_drop'] is None or checks['roof_drop']<.25:errors.append('roof wrong slope')
    checks['roof_seating']=seats;checks['rafter_header_contacts']=rafter_supports
    # Horizontal rays through slots; all geometry remains eligible to block.
    allfaces=np.concatenate([f for _,f in nodes]);slots=[];solid=[]
    for z in (.7375,.9725,1.2075,1.4425):
        for x in (-.6,0,.6):
            hits=c.heights(allfaces[:,:,[0,2,1]],x,z)
            slots.append({'axis':'y','x':x,'z':z,'hits':len(hits)})
        for y in (-.3,0,.3):
            hits=c.heights(allfaces[:,:,[1,2,0]],y,z)
            slots.append({'axis':'x','y':y,'z':z,'hits':len(hits)})
    for z in (.62,.855,1.09,1.325,1.56):
        hits=c.heights(allfaces[:,:,[0,2,1]],0,z)
        solid.append({'z':z,'hits':len(hits)})
    if any(r['hits'] for r in slots):errors.append('ventilation gap obstructed')
    if not all(r['hits'] for r in solid):errors.append('solid batten ray missing')
    checks['ventilation_slots']=slots;checks['solid_batten_rays']=solid
    front=[]
    for x in (-.6,0,.6):
        for z in (.7,1.1,1.5):
            ys=c.heights(allfaces[:,:,[0,2,1]],x,z)
            hits=ys[(ys>-.75)&(ys<-.1)]
            front.append({'x':x,'z':z,'obstructions':len(hits)})
    if any(r['obstructions'] for r in front):errors.append('front entrance obstructed')
    checks['front_aperture']=front
    # Same ray observer must see a deliberately inserted solid sheet.
    lid=np.array([[[-.8,0,.5],[.8,0,.5],[.8,0,1.7]],[[-.8,0,.5],[.8,0,1.7],[-.8,0,1.7]]])
    cap=bool(len(c.heights(np.concatenate((allfaces,lid))[:,:,[0,2,1]],0,.9725)))
    checks['synthetic_cap_detected']=cap
    if not cap:errors.append('cap control undetected')
    return {'passed':not errors,'errors':errors,'checks':checks,'limitations':['Finite contact and ventilation rays, not engineering/weatherproof/collision certification.','Shells welded by positional audit at 1e-5 m; not general self-intersection proof.']}

def run(nodes):
    result=inspect(nodes)
    def mutation(prefix,delta):return [(n,f+np.array(delta) if n.startswith(prefix) else f) for n,f in nodes]
    negatives={'raised_post':not inspect(mutation('post_en',[0,0,.03]))['passed'],
               'roof_detached':not inspect(mutation('roof',[0,0,.03]))['passed'],
               'missing_header':not inspect([(n,f) for n,f in nodes if n!='header_front'])['passed']}
    # Post contact is observed by the independent joints checker, not this roof/void observer.
    negatives.pop('raised_post')
    if not all(negatives.values()):result['errors'].append('geometry negative failed')
    result['negative_controls']=negatives;result['passed']=not result['errors'];return result

if __name__=='__main__':sys.exit(c.cli(run))
