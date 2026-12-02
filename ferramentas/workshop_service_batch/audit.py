"""Read actual batch GLBs using existing stdlib geometry reader; no trimesh.
Finite geometric resource checks only, not simulation/engineering certification.
"""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/workshop-service-batch'
SPEC=importlib.util.spec_from_file_location('workshop_service_geometry',ROOT/'ferramentas/workshop_interior/test_assets.py')
g=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(g)
EPS=2e-5


def bounds(ts):return ([min(p[k] for t in ts for p in t) for k in range(3)],[max(p[k] for t in ts for p in t) for k in range(3)])
def shift(ts,axis,d):return [[tuple(p[k]+(d if k==axis else 0) for k in range(3)) for p in t] for t in ts]
def heights(ts,x,z):return [h for h in (g.ray_height(x,z,t) for t in ts) if h is not None]


def saddle_contact(tank,support,spec):
    if not tank or not support:return False
    zlo=min(spec['radius']*math.sin(i*math.tau/spec['sides']) for i in spec['indices'])
    zhi=max(spec['radius']*math.sin(i*math.tau/spec['sides']) for i in spec['indices'])
    for fx in (.20,.50,.80):
        x=spec['x_range'][0]+fx*(spec['x_range'][1]-spec['x_range'][0])
        for fz in (.12,.32,.50,.68,.88):
            z=zlo+fz*(zhi-zlo);th=heights(tank,x,z);sh=heights(support,x,z)
            if not th or not sh:return False
            gap=min(th)-max(sh) if spec['side']=='below' else min(sh)-max(th)
            if abs(gap)>EPS:return False
    return True


def wheel_contact(wheel,axle,spec):
    if not wheel or not axle:return False
    cx,cy,cz=spec['center'];r=spec['radius'];inner=spec['inner_radius']
    wb,ab=bounds(wheel),bounds(axle)
    if abs(wb[0][1]-spec['ground'])>EPS:return False
    if any(abs(wb[j][0]-ab[j][0])>EPS for j in (0,1)):return False
    outer=[];innerpoints=[]
    for p in [p for t in wheel for p in t]:
        rr=math.hypot(p[1]-cy,p[2]-cz)
        if abs(rr-inner)<EPS:innerpoints.append(p)
        elif abs(rr-r)<EPS:outer.append(p)
        else:return False
    if not outer or not innerpoints:return False
    for p in [p for t in axle for p in t]:
        if abs(math.hypot(p[1]-cy,p[2]-cz)-inner)>EPS:return False
    return True


def audit(path):
    reader=g.GLB(path);meta=json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
    errors=[];objects={};counts={'meshes':0,'triangles':0,'tangent_corners':0,'degenerate_triangles':0};pairs=0
    for name,meshidx,matrix in reader.instances():
        counts['meshes']+=1;ts=[]
        if any(abs(matrix[i][j]-float(i==j))>1e-8 for i in range(4) for j in range(4)):errors.append('Unexpected transform '+name)
        for prim in reader.doc['meshes'][meshidx]['primitives']:
            attrs=prim['attributes'];p=reader.accessor(attrs['POSITION']);n=reader.accessor(attrs['NORMAL']);uv=reader.accessor(attrs['TEXCOORD_0']);t=reader.accessor(attrs['TANGENT']);ids=reader.accessor(prim['indices'])
            if not(len(p)==len(n)==len(uv)==len(t)) or len(ids)%3:raise ValueError('Attribute/index counts')
            if any(not math.isfinite(v) for data in (p,n,uv,t) for row in data for v in row):raise ValueError('Nonfinite data')
            for j in range(0,len(ids),3):
                ix=ids[j:j+3]
                if any(k<0 or k>=len(p) for k in ix):raise ValueError('Out of range index')
                tri=[p[k] for k in ix];e1=g.sub(tri[1],tri[0]);e2=g.sub(tri[2],tri[0]);normal=g.unit(g.cross(e1,e2));counts['triangles']+=1
                if g.norm(g.cross(e1,e2))<1e-10:counts['degenerate_triangles']+=1;errors.append('Degenerate '+name)
                d1=g.sub(uv[ix[1]],uv[ix[0]]);d2=g.sub(uv[ix[2]],uv[ix[0]]);det=d1[0]*d2[1]-d2[0]*d1[1]
                if abs(det)<1e-12:errors.append('Degenerate UV '+name);continue
                td=g.mul(g.sub(g.mul(e1,d2[1]),g.mul(e2,d1[1])),1/det)
                bd=g.mul(g.sub(g.mul(e2,d1[0]),g.mul(e1,d2[0])),1/det)
                for k in ix:
                    counts['tangent_corners']+=1
                    projected=g.unit(g.sub(td,g.mul(n[k],g.dot(n[k],td))))
                    if abs(g.norm(n[k])-1)>.001 or g.dot(normal,n[k])<.999:errors.append('Normal '+name)
                    if abs(g.norm(t[k][:3])-1)>.001 or abs(g.dot(n[k],t[k][:3]))>.001 or abs(abs(t[k][3])-1)>.001 or g.dot(t[k][:3],projected)<.999 or g.dot(g.cross(n[k],t[k][:3]),bd)*t[k][3]<=0:errors.append('Tangent '+name)
                ts.append(tri)
        objects[name]=ts
        edges={}
        for tri in ts:
            ps=[tuple(round(v,6) for v in p) for p in tri]
            for a,b in zip(ps,ps[1:]+ps[:1]):
                key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
        if any(c!=2 for c in edges.values()):errors.append('Open shell '+name)
        vol=sum(g.dot(t[0],g.cross(t[1],t[2])) for t in ts)/6
        if vol<=1e-10:errors.append('Nonpositive closed volume '+name)
    bb={n:bounds(ts) for n,ts in objects.items()}
    if set(meta['pieces'])!=set(objects):errors.append('Object inventory')
    contacts=[]
    for spec in meta['contacts']:
        c,s,axis=spec['child'],spec['support'],spec['axis'];ct,st=objects[c],objects[s]
        ok=g.contact_probe(ct,st,axis)
        controls=[not g.contact_probe(ct,[],axis),not g.contact_probe(shift(ct,axis,.002),st,axis),not g.contact_probe(shift(ct,axis,-.002),st,axis),not g.contact_probe(shift(ct,(axis+1)%3,5),st,axis)]
        contacts.append({**spec,'passed':ok,'controls':controls})
        if not ok or not all(controls):errors.append('Required contact '+c+' / '+s)
    special=[];allowed=set()
    for spec in meta['special']:
        if spec['kind']=='basin':continue
        if spec['kind']=='wheel_axle':
            w,a=objects[spec['wheel']],objects[spec['axle']]
            ok=wheel_contact(w,a,spec);negative=not wheel_contact(w,shift(a,1,.002),spec)
            allowed.add(frozenset((spec['wheel'],spec['axle'])))
            special.append({**spec,'passed':ok,'translated_axle_rejected':negative})
        else:
            tank,support=objects[spec['tank']],objects[spec['support']]
            ok=saddle_contact(tank,support,spec)
            negative=all(not saddle_contact(tank,shift(support,1,d),spec) for d in (.002,-.002)) and not saddle_contact(tank,[],spec)
            allowed.add(frozenset((spec['tank'],spec['support'])))
            special.append({**spec,'passed':ok,'removed_or_shifted_support_rejected':negative})
        if not ok or not negative:errors.append('Special interface '+spec['kind'])
    names=list(objects)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            pairs+=1;lo,hi=bb[a];bl,bh=bb[b]
            if frozenset((a,b)) in allowed:continue
            if all(min(hi[k],bh[k])-max(lo[k],bl[k])>EPS for k in range(3)):errors.append('Positive bounds overlap '+a+' / '+b)
            if any(hi[k]<bl[k]-EPS or bh[k]<lo[k]-EPS for k in range(3)):continue
            for ta in objects[a]:
                for tb in objects[b]:
                    if any(max(p[k] for p in ta)<min(p[k] for p in tb)-EPS or max(p[k] for p in tb)<min(p[k] for p in ta)-EPS for k in range(3)):continue
                    if g.coplanar_overlap(ta,tb)>1e-9:errors.append('Same-facing coplanar overlap '+a+' / '+b)
    lo=[min(b[0][k] for b in bb.values()) for k in range(3)];hi=[max(b[1][k] for b in bb.values()) for k in range(3)]
    if abs(lo[1])>EPS:errors.append('Absolute ground datum')
    grounds=[name for name in objects if name.startswith('Sapata') or name.startswith('Roda_')]
    if not grounds:errors.append('No ground pieces')
    for name in grounds:
        if abs(bb[name][0][1])>EPS:errors.append('Elevated/buried ground piece '+name)
    features=[]
    for spec in meta['special']:
        if spec['kind']!='basin':continue
        checks=[]
        xl,xh,zl,zh=spec['interior_rect']
        structural=[t for name in [spec['bottom']]+spec['wall_names'] for t in objects[name]]
        all_ts=[t for ts in objects.values() for t in ts]
        occluded_by_spout=0
        for i in range(5):
            for j in range(5):
                x=xl+(i+.5)*(xh-xl)/5;z=zl+(j+.5)*(zh-zl)/5
                hs=heights(structural,x,z);ok=bool(hs) and abs(max(hs)-spec['bottom_top'])<EPS;checks.append(ok)
                allhits=heights(all_ts,x,z)
                if allhits and max(allhits)>spec['rim_top']+EPS:
                    spout=heights(objects['Bico_cosmetico']+objects['Tubo_horizontal'],x,z)
                    if not spout or abs(max(allhits)-max(spout))>EPS:errors.append('Unexpected object obstructs basin')
                    else:occluded_by_spout+=1
        if not all(checks):errors.append('Basin opening rays')
        captri=[[(xl,spec['rim_top'],zl),(xh,spec['rim_top'],zl),(xh,spec['rim_top'],zh)],[(xl,spec['rim_top'],zl),(xh,spec['rim_top'],zh),(xl,spec['rim_top'],zh)]]
        capped_heights=heights(structural+captri,0,0)
        negative=abs(max(capped_heights)-spec['bottom_top'])>EPS
        if not negative:errors.append('Basin cap control failed')
        features.append({'kind':'basin','structural_vertical_rays':len(checks),'passed':all(checks),'full_model_spout_occlusions':occluded_by_spout,'synthetic_flat_cap_rejected':negative})
    if meta['sha256']!=reader.sha or counts['meshes']!=meta['meshes'] or counts['triangles']!=meta['triangles']:errors.append('Metadata/hash/count')
    for material in reader.doc['materials']:
        pbr=material['pbrMetallicRoughness']
        if not 0<=pbr['roughnessFactor']<=1 or not 0<=pbr['metallicFactor']<=1:errors.append('Material factor')
    return {'id':meta['id'],'model':path.relative_to(ROOT).as_posix(),'sha256':reader.sha,'passed':not errors,'errors':list(dict.fromkeys(errors)),'counts':counts,'contacts':contacts,'special_interfaces':special,'features':features,'pair_count':pairs,'ground_pieces':grounds,'bounds':{'min':lo,'max':hi,'size':[hi[k]-lo[k] for k in range(3)]},'limitations':['Finite surface samples and analytic radial/saddle contracts, not continuous physical simulation or engineering certification','AABB separation is conservative; named tank/saddle and tire/axle interfaces use dedicated surface/radial tests','No Godot, gameplay, animation, pressure, electrical or washing function']}


def main():
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);args=p.parse_args()
    path=args.path.resolve()
    if not path.is_relative_to((ROOT/'assets/environment_3d/workshop_service_batch').resolve()) and not path.is_relative_to((OUT/'rebuilds').resolve()):raise ValueError('Unowned model')
    report=audit(path);folder=OUT/'audit';folder.mkdir(parents=True,exist_ok=True)
    target=folder/(report['id']+'.json');target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'id':report['id'],'passed':report['passed'],'counts':report['counts'],'contacts':len(report['contacts']),'errors':report['errors']},ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
