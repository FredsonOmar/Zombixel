"""Finite support/open-sky/closed-piece checks on exported triangles, Y-up."""
from pathlib import Path
import hashlib
import importlib.util
import json
import numpy as np

R=Path(__file__).resolve().parents[2]
O=R/'output/plaza-timber-pergola'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

HELPER=load('pergola_triangle_helpers',R/'ferramentas/plaza_clock_tower/roof_check.py')
AUDIT=load('pergola_geometry_audit',R/'ferramentas/roadside_return_point/audit.py')
TOL=1e-5

def bounds(triangles):
    p=triangles.reshape(-1,3)
    return p.min(axis=0),p.max(axis=0)

def contacts(support,upper,axis,samples,label):
    lo,hi=bounds(support); ulo,uhi=bounds(upper)
    assert abs(hi[axis]-ulo[axis])<TOL,(label,'planes',hi,ulo)
    direction=np.zeros(3); direction[axis]=-1
    rows=[]
    for plane in samples:
        origin=np.array(plane,dtype=float)
        origin[axis]=hi[axis]+.002
        sh=HELPER.ray_hits(support,origin,direction)
        uh=HELPER.ray_hits(upper,origin,direction)
        assert sh and uh,(label,'missing triangle',origin)
        gap=abs(min(sh)-min(uh))
        assert gap<TOL,(label,'gap',gap)
        rows.append({'joint':label,'axis':axis,'origin':origin.tolist(),'gap':gap})
    return rows

def open_sky(triangles,samples):
    for x,z in samples:
        assert not HELPER.ray_hits(triangles,np.array([x,3.5,z]),np.array([0.,-1.,0.])),('blocked sky',x,z)

def main():
    model=O/'corrected.glb'; audit=AUDIT.RoadAudit(model); resource=audit.run()
    assert resource['status']=='PASS' and not resource['errors'] and not resource['warnings']
    parts=HELPER.transformed_parts(audit)
    expected={'Pad_':6,'Shoe_':6,'Post_':6,'Beam_':2,'Rafter_':9,'Slat_':7,'Brace_':12}
    for prefix,count in expected.items():
        assert sum(n.startswith(prefix) for n in parts)==count,(prefix,count)
    assert len(parts)==sum(expected.values())
    contact_rows=[]
    for name,post in parts.items():
        if not name.startswith('Post_'):continue
        tag=name.removeprefix('Post_'); pad=parts['Pad_'+tag]; shoe=parts['Shoe_'+tag]
        pl,ph=bounds(post); x=(pl[0]+ph[0])/2; z=(pl[2]+ph[2])/2
        assert abs(bounds(pad)[0][1])<TOL
        samples=[(x+dx,0,z+dz) for dx,dz in [(-.04,-.04),(0,0),(.04,.04)]]
        contact_rows+=contacts(pad,shoe,1,samples,'pad/shoe '+tag)
        contact_rows+=contacts(shoe,post,1,samples,'shoe/post '+tag)
        beam=next(t for n,t in parts.items() if n.startswith('Beam_') and bounds(t)[0][2]-TOL<=z<=bounds(t)[1][2]+TOL)
        contact_rows+=contacts(post,beam,1,samples,'post/beam '+tag)
    for name,rafter in parts.items():
        if not name.startswith('Rafter_'):continue
        rl,rh=bounds(rafter); x=(rl[0]+rh[0])/2
        for bn,beam in parts.items():
            if not bn.startswith('Beam_'):continue
            bl,bh=bounds(beam); z=(bl[2]+bh[2])/2
            contact_rows+=contacts(beam,rafter,1,[(x,0,z)],bn+'/'+name)
        for sn,slat in parts.items():
            if not sn.startswith('Slat_'):continue
            sl,sh=bounds(slat); z=(sl[2]+sh[2])/2
            contact_rows+=contacts(rafter,slat,1,[(x,0,z)],name+'/'+sn)
    for name,brace in parts.items():
        if not name.startswith('Brace_'):continue
        _,xs,ys,ss=name.split('_'); x,y,s=float(xs),float(ys),int(ss); z=-y
        post=parts['Post_'+xs+'_'+ys]
        beam=parts['Beam_'+ys]
        bl,bh=bounds(brace)
        top_vertices=brace.reshape(-1,3)
        top_vertices=top_vertices[np.abs(top_vertices[:,1]-bh[1])<TOL]
        beam_min,beam_max=bounds(beam)
        assert np.all(top_vertices[:,[0,2]]>=beam_min[[0,2]]-TOL) and np.all(top_vertices[:,[0,2]]<=beam_max[[0,2]]+TOL),(name,'unsupported end overhang')
        topx=(top_vertices[:,0].min()+top_vertices[:,0].max())/2
        contact_rows+=contacts(brace,beam,1,[(topx,0,z)],name+'/beam')
        # Outward ray through the vertical-cut end of brace and post face.
        origin=np.array([x,2.075,z]); direction=np.array([float(s),0.,0.])
        hits1=HELPER.ray_hits(post,origin,direction); hits2=HELPER.ray_hits(brace,origin,direction)
        assert hits1 and hits2 and abs(min(hits1)-min(hits2))<TOL,(name,hits1,hits2)
        contact_rows.append({'joint':name+'/post','gap':abs(min(hits1)-min(hits2))})
    closed=[]
    for name,triangles in parts.items():
        edges={}; volume=0.
        for triangle in triangles:
            vertices=[tuple(np.round(v,7)) for v in triangle]
            volume+=float(np.dot(triangle[0],np.cross(triangle[1],triangle[2])))/6
            for i in range(3):
                a,b=vertices[i],vertices[(i+1)%3];key=tuple(sorted((a,b)))
                edges.setdefault(key,[]).append(1 if a<b else -1)
        assert all(len(v)==2 and sum(v)==0 for v in edges.values()),('open/inconsistent shell',name)
        assert volume>1e-8,('inward/zero volume',name,volume)
        closed.append({'name':name,'volume':volume,'edges':len(edges)})
    all_triangles=np.concatenate(list(parts.values()))
    sky_samples=[(-2.72+(i+.5)*.68,z) for i in range(8) for z in (-.75,-.25,.25,.75)]
    open_sky(all_triangles,sky_samples)
    cap=np.array([[[-3,3.2,-2],[3,3.2,-2],[3,3.2,2]],[[-3,3.2,-2],[3,3.2,2],[-3,3.2,2]]])
    try:open_sky(np.concatenate([all_triangles,cap]),sky_samples)
    except AssertionError:cap_rejected=True
    else:raise AssertionError('Capped sky negative control accepted')
    post=next(v for n,v in parts.items() if n.startswith('Post_')); shoe=next(v for n,v in parts.items() if n.startswith('Shoe_')); lo,hi=bounds(post)
    lifted=post+np.array([0,.02,0])
    try:contacts(shoe,lifted,1,[((lo[0]+hi[0])/2,0,(lo[2]+hi[2])/2)],'lifted control')
    except AssertionError:lift_rejected=True
    else:raise AssertionError('Floating-post negative control accepted')
    report={'status':'PASS','model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'tolerance':TOL,'counts':expected,'contact_samples':contact_rows,'closed_shells':closed,'sky_samples':sky_samples,'negative_controls':{'synthetic_sky_cap_rejected':cap_rejected,'lifted_post_rejected':lift_rejected},'limitations':['Finite contact/sky rays, not exhaustive assembly self-intersections or continuous geometry clearance.','Closed pieces are not structural certification. No collision, engine, navigation or human acceptance.']}
    (O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('PASS',len(parts),'closed shells;',len(contact_rows),'contact samples;',len(sky_samples),'open sky rays; both negative controls rejected')

if __name__=='__main__':main()
