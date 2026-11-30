"""Exported triangle checks; finite samples are not structural certification."""
from pathlib import Path
import json, sys, hashlib
import numpy as np
from audit_glb import Audit, ROOT
from audit_geometry import triangles, ray_hit


def inspect(path):
    audit=Audit(Path(path)); audit.parse()
    assert not audit.errors, audit.errors
    # Convert the full scene transform result from glTF Y-up to authored Z-up.
    parts=[]
    for name,t in triangles(audit):
        t=t[:,:,[0,2,1]].copy();t[:,:,1]*=-1
        # Axis conversion here has positive determinant, preserving winding.
        parts.append((name,t))
    checks=[]
    def check(name,ok,detail): checks.append({'name':name,'passed':bool(ok),'detail':detail})
    def get(prefix): return [(n,t) for n,t in parts if n==prefix or n.startswith(prefix+'.') or n.startswith(prefix+'_')]
    def hit(items,origin,direction,limit=20):
        return ray_hit(np.concatenate([t for _,t in items]),origin,direction,limit) if items else None
    for name,t in parts:
        # Weld coincident glTF seam vertices only in this read-only audit.
        pts=t.reshape(-1,3); keys=np.round(pts/1e-6).astype(np.int64)
        _,indices=np.unique(keys,axis=0,return_inverse=True); idx=indices.reshape(-1,3)
        edges={}
        for face in idx:
            for a,b in zip(face,np.roll(face,-1)):
                k=tuple(sorted((int(a),int(b))));edges.setdefault(k,[]).append((int(a),int(b)))
        closed=all(len(es)==2 and es[0]==tuple(reversed(es[1])) for es in edges.values())
        volume=float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
        check('closed outward mesh '+name,closed and volume>1e-9,{'signed_volume':volume,'edges':len(edges)})
    posts=get('sineira_pilar'); bases=get('sineira_base'); roofs=get('agua_telhado')
    check('two bell-cote supports and roof-fit bases',len(posts)==len(bases)==2,{'posts':len(posts),'bases':len(bases)})
    for name,t in posts:
        lo=t.min(axis=(0,1));hi=t.max(axis=(0,1));c=(lo+hi)/2
        d=hit(bases,[c[0],c[1],lo[2]+.03],[0,0,-1],.1)
        check('pillar rests on plinth '+name,d is not None and abs(d-.03)<1e-5,{'hit':d})
    for name,t in bases:
        lo=t.min(axis=(0,1));hi=t.max(axis=(0,1))
        for f in (.25,.75):
            x=lo[0]+(hi[0]-lo[0])*f;y=(lo[1]+hi[1])/2
            down=hit(roofs,[x,y,6.3],[0,0,-1]);up=hit([(name,t)],[x,y,5.3],[0,0,1])
            gap=None if down is None or up is None else (5.3+up)-(6.3-down)
            check('roof fitted plinth '+name+' '+str(f),gap is not None and abs(gap)<1e-5,{'gap_m':gap})
    gables=get('empena')
    for y in (-4.84,4.84):
        for x in (-2.8,-1.7,1.7,2.8):
            up=hit(roofs,[x,y,4.0],[0,0,1]);down=hit(gables,[x,y,6.5],[0,0,-1])
            gap=None if up is None or down is None else (4+up)-(6.5-down)
            check('roof meets gable '+str((x,y)),gap is not None and abs(gap)<1e-4,{'gap_m':gap})
    facade=[(n,t) for n,t in parts if n.startswith('fachada_')]
    for x,z in [(0,1),(.6,2.8),(0,3.4)]:
        check('front arch aperture '+str((x,z)),hit(facade,[x,-5.2,z],[0,1,0],.6) is None,{})
    check('front arch opaque shoulder',hit(facade,[1.4,-5.2,2],[0,1,0],.6) is not None,{})
    for side in (-1,1):
        shell=[(n,t) for n,t in parts if n.startswith('lateral_'+str(side)+'_')]
        for y in (-2.25,2.25):
            for z in (2.1,2.95):
                check('side arch aperture '+str((side,y,z)),hit(shell,[side*3.2,y,z],[-side,0,0],.6) is None,{})
    bell=get('sino_cosmetico');hanger=get('sino_suporte');beam=get('sineira_travessa')
    for label,a,b in [('bell/hanger',bell,hanger),('hanger/beam',hanger,beam)]:
        if a and b:
            aa=np.concatenate([t for _,t in a]);bb=np.concatenate([t for _,t in b]);over=np.minimum(aa.max(axis=(0,1)),bb.max(axis=(0,1)))-np.maximum(aa.min(axis=(0,1)),bb.min(axis=(0,1)))
            check(label+' overlapping support envelopes',min(over)>=-1e-6,{'overlap':over.tolist()})
        else: check(label,False,'missing')
    foundation=get('fundacao')
    for prefix in ('degrau_inferior','degrau_superior','fundacao'):
        for name,t in get(prefix):
            check('grounded volume '+name,abs(float(t[:,:,2].min()))<1e-6,{'bottom_z':float(t[:,:,2].min())})
    report={'asset':str(path),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'status':'PASS' if checks and all(c['passed'] for c in checks) else 'FAIL','checks':checks,'limitations':['Closed individual meshes do not prove union watertightness or absence of overlaps.','Contact/opening rays are finite samples; bell attachment envelopes are conservative, not structural certification.','No gameplay collision/navigation/engine/human approval.']}
    return report

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'output/rural-chapel/chapel_candidate.glb'
    result=inspect(path);out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'output/rural-chapel/geometry.json'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(result['status'],sum(c['passed'] for c in result['checks']),'/',len(result['checks']))
    print(json.dumps([c for c in result['checks'] if not c['passed']],ensure_ascii=False)[:3500])
    sys.exit(0 if result['status']=='PASS' else 1)
