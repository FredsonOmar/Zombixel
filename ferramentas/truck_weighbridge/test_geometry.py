"""Measure transformed staged triangles in Blender's author frame (X travel, Z up).
python -B ferramentas/truck_weighbridge/test_geometry.py [model.glb] or --self-test
Finite samples, tolerances in metres; no structural or physics certification.
"""
import argparse
import collections
import hashlib
import json
import sys
import numpy as np
import audit_export as api

CONTACT = .025  # supports and deck joints
GRID = 1e-5   # welded-position edge grid

def collect(path):
    val = api.load('weighbridge_geom_validator', api.ROOT/'ferramentas/fuel_station/validate.py')
    garage = api.load('weighbridge_geom_scene', api.ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    a = val.Audit(path); report = a.run()
    if report['errors'] or report['warnings']: raise ValueError('GLB audit: '+str(report))
    nodes=[]; seen=set()
    def visit(i, parent):
        if i in seen: raise ValueError('cycle or multiple parents')
        seen.add(i); node=a.doc['nodes'][i]; m=parent @ garage.local_matrix(node)
        if not np.isfinite(m).all() or np.linalg.det(m[:3,:3]) <= 1e-12: raise ValueError('invalid or reflected transform')
        if 'mesh' in node:
            chunks=[]
            for prim in a.doc['meshes'][node['mesh']]['primitives']:
                if prim.get('mode',4)!=4: raise ValueError('non-triangle primitive')
                v=np.asarray(a.accessor(prim['attributes']['POSITION'])[1],float)
                v=v @ m[:3,:3].T + m[:3,3]; v=v[:,[0,2,1]]*[1,-1,1]
                ix=np.asarray(a.accessor(prim['indices'])[1],int).reshape(-1) if 'indices' in prim else np.arange(len(v))
                chunks.append(v[ix.reshape(-1,3)])
            if chunks: nodes.append((node.get('name',''),np.concatenate(chunks)))
        for child in node.get('children',[]): visit(child,m)
    for root in a.doc['scenes'][a.doc.get('scene',0)].get('nodes',[]): visit(root,np.eye(4))
    if not nodes: raise ValueError('no active scene geometry')
    return nodes

def heights(faces,x,y):
    a=faces[:,0,:]; e=faces[:,1,:]-a; f=faces[:,2,:]-a
    det=e[:,0]*f[:,1]-e[:,1]*f[:,0]; valid=np.abs(det)>1e-12; safe=np.where(valid,det,1.)
    dx=x-a[:,0]; dy=y-a[:,1]
    u=(dx*f[:,1]-dy*f[:,0])/safe; v=(e[:,0]*dy-e[:,1]*dx)/safe
    mask=valid & (u>=-1e-8) & (v>=-1e-8) & (u+v<=1+1e-8)
    return (a[:,2]+u*e[:,2]+v*f[:,2])[mask]

def shell(faces):
    # Require every connected shell to be closed and outward, not just total volume.
    vertices=np.rint(faces/GRID).astype(np.int64); edges=collections.defaultdict(list)
    for i, tri in enumerate(vertices):
        pts=[tuple(p) for p in tri]
        for a,b in zip(pts,pts[1:]+pts[:1]): edges[tuple(sorted((a,b)))].append((i,a,b))
    bad=sum(len(e)!=2 or e[0][1:] != (e[1][2],e[1][1]) for e in edges.values())
    neighbors=[set() for _ in faces]
    for e in edges.values():
        for i,_,_ in e:
            neighbors[i].update(j for j,_,_ in e if i!=j)
    remaining=set(range(len(faces))); volumes=[]
    while remaining:
        stack=[remaining.pop()]; component=[]
        while stack:
            i=stack.pop(); component.append(i)
            for j in neighbors[i] & remaining: remaining.remove(j); stack.append(j)
        f=faces[component]; volume=float(np.einsum('ij,ij->i',f[:,0],np.cross(f[:,1],f[:,2])).sum()/6); volumes.append(volume)
    return {'bad_edges':bad,'component_volumes':volumes,'passed':bad==0 and bool(volumes) and all(v>1e-8 for v in volumes)}

def inspect(nodes):
    errors=[]; checks={}
    def check(ok,msg):
        if not ok: errors.append(msg)
    def group(prefix,count):
        items=[(n,f) for n,f in nodes if n.startswith(prefix)]
        check(len(items)==count, f'{prefix}: expected {count}, got {len(items)}')
        return items
    shells=[{'node':n,**shell(f)} for n,f in nodes]; checks['shells']=shells
    for s in shells: check(s['passed'],'closure/winding: '+s['node'])
    faces=np.concatenate([f for _,f in nodes]); lo=faces.min(axis=(0,1)); hi=faces.max(axis=(0,1))
    checks['bounds_author_xyz']={'min':lo.tolist(),'max':hi.tolist(),'dimensions':(hi-lo).tolist()}
    check(np.all(np.abs(lo-[-8,-2.87,0])< [.05,.06,.03]) and np.all(np.abs(hi-[8,1.8,1.37])<[.05,.06,.06]),'asset bounds differ from authored design')
    decks=sorted(group('Placa_pesagem_',4),key=lambda p:p[1][:,:,0].mean())
    beams=group('Viga_longitudinal_',2); supports=group('Apoio_concreto_',2)
    ramps=group('Rampa_',2); rails=group('Guia_lateral_',2)
    base=group('Base_pedestal',1); column=group('Coluna_pedestal',1); indicator=group('Caixa_indicador_lisa',1)
    if len(decks)==4:
        joints=[]
        for (_,a),(_,b) in zip(decks,decks[1:]):
            gap=float(b[:,:,0].min()-a[:,:,0].max()); joints.append(gap); check(-.001<=gap<=CONTACT,'deck expansion gap invalid')
        checks['deck_joint_gaps_m']=joints
        # Rays hit real triangles, not AABB volumes. Sample both support lines per plate.
        samples=[]
        for name,plate in decks:
            xs=np.linspace(plate[:,:,0].min()+.15,plate[:,:,0].max()-.15,3)
            for x in xs:
                for y in (-1.16,1.16):
                    dh=heights(plate,x,y); bh=np.concatenate([heights(f,x,y) for _,f in beams]) if beams else np.array([])
                    sh=np.concatenate([heights(f,x,y) for _,f in supports]) if supports else np.array([])
                    dg=float(dh.min()-bh.max()) if len(dh) and len(bh) else None
                    bg=float(bh.min()-sh.max()) if len(bh) and len(sh) else None
                    samples.append({'deck':name,'x':float(x),'y':y,'deck_beam_gap':dg,'beam_plinth_gap':bg})
                    check(dg is not None and abs(dg)<=CONTACT and bg is not None and abs(bg)<=CONTACT,'missing/disconnected deck support '+name)
        checks['support_samples']=samples
    if len(decks)==4 and len(ramps)==2:
        ramp_checks=[]
        for name,r in ramps:
            side=-1 if r[:,:,0].mean()<0 else 1; end=decks[0][1] if side<0 else decks[-1][1]
            inner=float(r[:,:,0].max() if side<0 else r[:,:,0].min()); outer=float(r[:,:,0].min() if side<0 else r[:,:,0].max())
            edge=float(end[:,:,0].min() if side<0 else end[:,:,0].max()); gap=abs(inner-edge)
            vals=[]
            for t in (.05,.25,.5,.75,.95):
                x=outer+(inner-outer)*t
                for y in (-1.4,0,1.4):
                    h=heights(r,x,y); expected=.63*t
                    z=float(h.max()) if len(h) else None; vals.append({'x':float(x),'y':y,'height':z,'expected':expected})
                    check(z is not None and abs(z-expected)<=CONTACT, 'ramp surface/grade: '+name)
            check(gap<=CONTACT and abs(float(r[:,:,2].max()-end[:,:,2].max()))<=CONTACT and abs(float(r[:,:,2].min()))<=CONTACT,'ramp/deck/grade discontinuity '+name)
            check(abs(inner-outer-(2.6 if side<0 else -2.6))<.05,'ramp length/direction '+name)
            ramp_checks.append({'node':name,'joint_gap_m':gap,'samples':vals})
        checks['ramps']=ramp_checks
    guide_samples=[]
    for name,f in rails:
        check(f[:,:,1].min()>=1.625-1e-5 or f[:,:,1].max()<=-1.625+1e-5,'guide intrudes into lane '+name)
        check(f[:,:,2].max()<=.9,'guide exceeds low rail envelope '+name)
        # Sample the 15 mm inboard bearing strip, not the rail's unsupported center.
        sign=np.sign(f[:,:,1].mean())
        inner=float(f[:,:,1].min() if sign>0 else f[:,:,1].max())
        y=inner+sign*.0075
        for deck_name,plate in decks:
            for x in np.linspace(plate[:,:,0].min()+.15,plate[:,:,0].max()-.15,3):
                rh=heights(f,x,y); dh=heights(plate,x,y)
                gap=float(rh.min()-dh.max()) if len(rh) and len(dh) else None
                guide_samples.append({'guide':name,'deck':deck_name,'x':float(x),'y':float(y),'gap_m':gap})
                check(gap is not None and abs(gap)<=CONTACT,'missing/disconnected guide support '+name)
    checks['guide_support_samples']=guide_samples
    if len(base)==1:
        name,f=base[0]; lo=f.min(axis=(0,1)); hi=f.max(axis=(0,1)); samples=[]
        # Ground is the authored z=0 plane, not an exported mesh.
        for x in np.linspace(lo[0]+.05,hi[0]-.05,3):
            for y in np.linspace(lo[1]+.05,hi[1]-.05,3):
                h=heights(f,x,y); gap=float(h.min()) if len(h) else None
                samples.append({'x':float(x),'y':float(y),'ground_gap_m':gap})
                check(gap is not None and abs(gap)<=CONTACT,'missing/disconnected pedestal ground support '+name)
        checks['pedestal_ground_samples']=samples
    # Vertical rays over the traversable surfaces against all other actual triangles.
    # The clearance volume is sampled, not a swept collision proof.
    obstacles=[f for n,f in nodes if not n.startswith(('Placa_pesagem_','Rampa_'))]
    lane_samples=[]
    for name,surface in decks+ramps:
        for x in np.linspace(surface[:,:,0].min()+.1,surface[:,:,0].max()-.1,9):
            for y in np.linspace(-1.5,1.5,7):
                h=heights(surface,x,y); z=float(h.max()) if len(h) else None
                hits=[]
                if z is not None:
                    for f in obstacles:
                        hits.extend(float(v) for v in heights(f,x,y) if z+.01 < v <= z+2.5)
                lane_samples.append({'surface':name,'x':float(x),'y':float(y),'surface_z':z,'obstacle_hits':len(hits)})
                check(z is not None and not hits,'lane obstacle or missing surface '+name)
    checks['lane_samples']=lane_samples
    if len(base)==len(column)==len(indicator)==1:
        for (na,a),(nb,b) in ((base[0],column[0]),(column[0],indicator[0])):
            gap=float(b[:,:,2].min()-a[:,:,2].max())
            check(abs(gap)<=CONTACT, f'pedestal joint gap/overlap {na}/{nb}: {gap}')
    return {'passed':not errors,'errors':errors,'checks':checks,'tolerances':{'contact_m':CONTACT,'weld_grid_m':GRID},'limitations':['Finite samples; authored design dimensions, not engineering certification.']}

def controls():
    # Open and inward shells must fail independently of the real asset.
    tri=np.array([[[0.,0,0],[1,0,0],[0,1,0]]])
    assert not shell(tri)['passed']
    assert len(heights(tri,.2,.2))==1 and len(heights(tri,2,2))==0
    assert not inspect([('missing',tri)])['passed']
    return {'open_shell_rejected':True,'triangle_ray_hit_and_miss':True,'missing_parts_rejected':True}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('model',nargs='?',type=api.Path,default=api.DEFAULT); p.add_argument('--self-test',action='store_true'); args=p.parse_args()
    try:
        c=controls()
        if args.self_test: report={'passed':True,'controls':c}
        else:
            path=args.model.resolve(); nodes=collect(path); report=inspect(nodes)
            # Reuse actual meshes; mutations never reach disk. Detect each defect category.
            mutations={
                'removed_plinth': [(n,f) for n,f in nodes if not n.startswith('Apoio_concreto_')],
                'raised_ramps': [(n,f+np.array([0,0,.1]) if n.startswith('Rampa_') else f) for n,f in nodes],
                'intruding_guides': [(n,f-np.array([0,np.sign(f[:,:,1].mean())*.3,0]) if n.startswith('Guia_lateral_') else f) for n,f in nodes],
                'lifted_guides': [(n,f+np.array([0,0,.1]) if n.startswith('Guia_lateral_') else f) for n,f in nodes],
                'lifted_pedestal': [(n,f+np.array([0,0,.1]) if n.startswith(('Base_pedestal','Coluna_pedestal','Caixa_indicador_lisa')) else f) for n,f in nodes],
            }
            plate=next(f for n,f in nodes if n.startswith('Placa_pesagem_'))
            pedestal=next(f for n,f in nodes if n.startswith('Base_pedestal'))
            center=(pedestal.min(axis=(0,1))+pedestal.max(axis=(0,1)))/2
            target=np.array([(plate[:,:,0].min()+plate[:,:,0].max())/2,0.,.73])
            mutations['lane_obstacle']=nodes+[('Injected_obstacle',pedestal+target-center)]
            expected={'removed_plinth':'missing/disconnected deck support', 'raised_ramps':'ramp surface/grade', 'intruding_guides':'guide intrudes', 'lifted_guides':'missing/disconnected guide support', 'lifted_pedestal':'missing/disconnected pedestal ground support', 'lane_obstacle':'lane obstacle'}
            controls_real={k:any(expected[k] in e for e in inspect(v)['errors']) for k,v in mutations.items()}
            if not all(controls_real.values()): report['errors'].append('real-mesh negative control failed: '+str(controls_real)); report['passed']=False
            report.update(model=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),controls=c,real_mesh_controls=controls_real)
    except Exception as exc: report={'passed':False,'errors':[str(exc)]}
    print(json.dumps(report,indent=2,ensure_ascii=False)); return 0 if report['passed'] else 1
if __name__=='__main__': sys.exit(main())
