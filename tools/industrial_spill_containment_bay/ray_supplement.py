"""Triangle-ray and contact-mutation supplement; no geometry is written."""
import sys
sys.dont_write_bytecode = True
import argparse, copy, hashlib, json
from pathlib import Path
import numpy as np
import audit

ROOT = Path(__file__).resolve().parents[2]
EPS = audit.EPS

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def first_hit(objects, origin, direction):
    # Two-sided Moller-Trumbore in transformed GLB coordinates.
    o=np.array(origin,float); d=np.array(direction,float); hits=[]
    for name, triangles in objects.items():
        for index, triangle in enumerate(triangles):
            a,b,c=np.array(triangle,float); e1=b-a; e2=c-a
            h=np.cross(d,e2); det=np.dot(e1,h)
            if abs(det)<1e-12: continue
            inv=1/det; s=o-a; u=inv*np.dot(s,h)
            if u < -1e-9 or u > 1+1e-9: continue
            q=np.cross(s,e1); v=inv*np.dot(d,q)
            if v < -1e-9 or u+v > 1+1e-9: continue
            distance=inv*np.dot(e2,q)
            if distance > 1e-9: hits.append((float(distance),name,index))
    if not hits: return None
    distance,name,index=min(hits)
    return {'object':name,'triangle':index,'distance':distance,'y':float(o[1]+distance*d[1])}

def rays(objects):
    samples=[]; errors=[]
    def test(label,x,z,origin_y,direction,expected,y):
        hit=first_hit(objects,[x,origin_y,z],[0,direction,0])
        ok=hit is not None and hit['object']==expected and abs(hit['y']-y)<EPS
        samples.append({'label':label,'origin':[x,origin_y,z],'direction':[0,direction,0],'expected_object':expected,'expected_y':y,'hit':hit,'passed':bool(ok)})
        if not ok: errors.append(label)
    # Midpoints of all 11 nominal slat gaps, sampled along three longitudinal positions.
    for i in range(11):
        x=-.84+i*.14+.11
        for z in (-.30,0,.30): test(f'gap_{i:02d}_{z}',x,z,.5,-1,'floor',.08)
    # Centerline of each slat and exposed inspection strips beyond their ends.
    for i in range(12): test(f'slat_{i:02d}',-.80+i*.14,0,.5,-1,f'slat_{i:02d}',.28)
    for x in (-.7,0,.7):
        for z in (-.57,.57): test(f'strip_{x}_{z}',x,z,.5,-1,'floor',.08)
    for x in (-.7,0,.7):
        for z in (-.3,0,.3): test(f'underside_{x}_{z}',x,z,-.2,1,'floor',0.)
    return samples,errors

def contact_mutation(objects, name, sign):
    # Fixed nominal slat_00 / ledge_0 patch, not derived from surviving faces.
    x0,x1=-.84,-.76; z0,z1=-.52,-.46
    rect=[[[x0,z0],[x1,z0],[x1,z1]],[[x0,z0],[x1,z1],[x0,z1]]]
    areas=[]
    for i,t in enumerate(objects[name]):
        a=np.array(t); cross=np.cross(a[1]-a[0],a[2]-a[0])
        if np.max(abs(a[:,1]-.24))>EPS or sign*cross[1]<=0: continue
        tri=a[:,[0,2]].tolist()
        area=sum(audit.g.overlap_area(tri,r) for r in rect)
        areas.append((area,i))
    if not areas: raise ValueError('contact triangle not found')
    area,index=max(areas)
    if area<=1e-8: raise ValueError('selected triangle does not overlap contact patch')
    mutated=copy.deepcopy(objects); triangle=mutated[name].pop(index)
    errors,joints=audit.geometry(mutated)
    key='slat_00 / ledge_0'; joint=joints.get(key,{})
    rejected=('joint surface slat_00 ledge_0') in errors
    return {'object':name,'triangle_index':index,'triangle':triangle,'removed_patch_area':area,'joint_after':joint,'joint_surface_rejected':rejected,'passed':bool(rejected and area>1e-8)}

def main():
    p=argparse.ArgumentParser(); p.add_argument('model',type=Path); p.add_argument('report',type=Path); args=p.parse_args()
    root=(ROOT/'output/industrial-spill-containment-bay').resolve(); model=args.model.resolve(); out=args.report.resolve()
    if not model.is_relative_to(root) or not out.is_relative_to(root/'audits') or out.exists(): raise ValueError('unsafe input or existing report')
    reader,objects,_,_,_=audit.load(model)
    samples,errors=rays(objects)
    closed=copy.deepcopy(objects)
    # Real two-triangle lid across all inspection openings, independent synthetic mutation in memory.
    closed['synthetic_lid']=[[[-.92,.35,-.62],[.92,.35,-.62],[.92,.35,.62]],[[-.92,.35,-.62],[.92,.35,.62],[-.92,.35,.62]]]
    _,closed_errors=rays(closed)
    no_floor=copy.deepcopy(objects); no_floor.pop('floor')
    _,floor_errors=rays(no_floor)
    controls={'closed_lid':{'passed':any(x.startswith('gap_') for x in closed_errors),'failed_samples':closed_errors},'removed_floor':{'passed':any(x.startswith('gap_') for x in floor_errors) and any(x.startswith('underside_') for x in floor_errors),'failed_samples':floor_errors},'lost_slat_contact_triangle':contact_mutation(objects,'slat_00',-1),'lost_ledge_contact_triangle':contact_mutation(objects,'ledge_0',1)}
    ok=not errors and all(v['passed'] for v in controls.values())
    report={'passed':ok,'model':str(model),'sha256':reader.sha,'supplement_sha256':sha(__file__),'audit_sha256':sha(audit.__file__),'helper_sha256':sha(audit.HELPER),'position_tolerance_m':EPS,'samples':samples,'sample_errors':errors,'controls':controls,'limitations':['Finite vertical two-sided rays sample only nominated locations, not continuous aperture or watertightness.','Contact triangle controls use existing box audit clipping at one slat/ledge interface; not all interfaces are mutation-tested here.','Synthetic mutations exist in memory only; not GLB exports.','No Godot import, visual, physics, containment or structural certification.']}
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    reread=json.loads(out.read_text(encoding='utf8'))
    if reread['sha256']!=sha(model) or reread['passed'] is not ok: raise ValueError('receipt verification failed')
    print(json.dumps({'report':str(out),'sha256':reader.sha,'passed':ok,'samples':len(samples),'errors':errors,'controls':{k:v['passed'] for k,v in controls.items()}},indent=2))
    return 0 if ok else 1
if __name__=='__main__': sys.exit(main())
