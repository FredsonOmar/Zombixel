#!/usr/bin/env python3
"""Independent offline audit of the exported restroom GLB, never runs Godot.

python ferramentas/hospital_restroom/test_assets.py [path/to/export.glb]
python ferramentas/hospital_restroom/test_assets.py --self-test
Results: output/hospital-restroom/validation.json. Exit 0 only on complete pass.
Geometric thresholds are inspection heuristics, not engineering or accessibility criteria.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/hospital_restroom/hospital_restroom.glb'
REPORT = ROOT / 'output/hospital-restroom/validation.json'

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

# Shared validators are read-only and do not import builders or the engine.
Audit = load_module('fuel_audit', ROOT / 'ferramentas/fuel_station/validate.py').Audit
mat = load_module('gateway_geometry', ROOT / 'ferramentas/walled_gateway/test_assets.py')

def rays(triangles, origins, direction, limit=float('inf')):
    """Double-sided Moller-Trumbore; returns nearest positive distances per ray."""
    tris = np.asarray(triangles, dtype=float).reshape((-1, 3, 3))
    d = np.asarray(direction, dtype=float)
    d /= np.linalg.norm(d)
    if not len(tris):
        return [None] * len(origins)
    a, e1, e2 = tris[:, 0], tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0]
    h = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, h)
    good = np.abs(det) > 1e-10
    inv = np.zeros_like(det)
    inv[good] = 1.0 / det[good]
    answers = []
    for origin in origins:
        s = np.asarray(origin) - a
        u = np.einsum('ij,ij->i', s, h) * inv
        q = np.cross(s, e1)
        v = q @ d * inv
        t = np.einsum('ij,ij->i', e2, q) * inv
        mask = good & (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8) & (t > 1e-7) & (t <= limit)
        answers.append(float(np.min(t[mask])) if np.any(mask) else None)
    return answers

def scene(audit):
    doc = audit.doc
    objects, seen = [], set()
    def visit(index, parent):
        if index in seen:
            raise ValueError('cycle or multiply parented node')
        seen.add(index)
        n = doc['nodes'][index]
        world = parent @ np.asarray(mat.node_matrix(n), dtype=float)
        if not np.isfinite(world).all() or abs(np.linalg.det(world[:3,:3])) < 1e-12:
            raise ValueError('non-finite or singular node transform: ' + str(n.get('name', index)))
        if 'mesh' in n:
            triangles = []
            for prim in doc['meshes'][n['mesh']]['primitives']:
                if prim.get('mode', 4) != 4:
                    raise ValueError('geometry sampling requires TRIANGLES mode')
                p = np.asarray(audit.accessor(prim['attributes']['POSITION'])[1], dtype=float)
                p = (np.c_[p, np.ones(len(p))] @ world.T)[:, :3]
                inds = [x[0] for x in audit.accessor(prim['indices'])[1]] if 'indices' in prim else list(range(len(p)))
                triangles.extend(p[np.asarray(inds).reshape(-1, 3)])
            triangles = np.asarray(triangles).reshape(-1,3,3)
            points = triangles.reshape(-1,3)
            if not len(points): raise ValueError('empty mesh node')
            objects.append({'name': n.get('name',''), 'triangles': triangles, 'min': points.min(axis=0), 'max': points.max(axis=0)})
        for child in n.get('children', []): visit(child, world)
    for i in doc['scenes'][doc.get('scene', 0)]['nodes']: visit(i, np.eye(4))
    return objects

def uv_basis(audit):
    total = invalid_uv = invalid_tangent = 0
    for mesh in audit.doc.get('meshes', []):
        for p in mesh['primitives']:
            attrs = p['attributes']
            if not {'POSITION','NORMAL','TANGENT','TEXCOORD_0'} <= attrs.keys():
                raise ValueError('primitive missing POSITION/NORMAL/TANGENT/TEXCOORD_0')
            if p.get('mode',4) != 4: raise ValueError('UV basis requires TRIANGLES mode')
            pos, uv, normals, tangents = [np.asarray(audit.accessor(attrs[k])[1], dtype=float) for k in ('POSITION','TEXCOORD_0','NORMAL','TANGENT')]
            inds = np.asarray([x[0] for x in audit.accessor(p['indices'])[1]] if 'indices' in p else list(range(len(pos)))).reshape(-1,3)
            e1, e2 = pos[inds[:,1]]-pos[inds[:,0]], pos[inds[:,2]]-pos[inds[:,0]]
            d1, d2 = uv[inds[:,1]]-uv[inds[:,0]], uv[inds[:,2]]-uv[inds[:,0]]
            det = d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
            valid = np.abs(det)>1e-12
            total += len(det); invalid_uv += int((~valid).sum())
            safe = np.where(valid,det,1)
            s = (e1*d2[:,1,None]-e2*d1[:,1,None])/safe[:,None]
            b = (e2*d1[:,0,None]-e1*d2[:,0,None])/safe[:,None]
            for j in range(3):
                n, t = normals[inds[:,j]], tangents[inds[:,j]]
                projected = s - np.einsum('ij,ij->i', n, s)[:,None]*n
                length = np.linalg.norm(projected, axis=1)
                alignment = np.einsum('ij,ij->i', projected,t[:,:3])/np.maximum(length,1e-30)
                hand = np.einsum('ij,ij->i',np.cross(n,t[:,:3]),b)*t[:,3]
                invalid_tangent += int((valid & ((length < 1e-9) | (alignment <= .5) | (hand <= 0))).sum())
    return {'triangles':total,'degenerate_uv_triangles':invalid_uv,'bad_tangent_corners':invalid_tangent}

def selected(objects, terms, exclusions=()):
    return [o for o in objects if any(t in o['name'].casefold() for t in terms) and not any(t in o['name'].casefold() for t in exclusions)]

def triangle_box_intersections(triangles, center, half):
    """Triangle/axis-aligned box SAT, including touching; no ray-grid gaps."""
    t=np.asarray(triangles,float).reshape(-1,3,3)-center
    edges=np.stack((t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2]),axis=1)
    active=np.ones(len(t),dtype=bool)
    axes=[np.broadcast_to(v,(len(t),3)) for v in np.eye(3)]
    axes.append(np.cross(edges[:,0],edges[:,1]))
    for e in range(3):
        for axis in np.eye(3): axes.append(np.cross(edges[:,e],axis))
    for axis in axes:
        projection=np.einsum('nij,nj->ni',t,axis)
        radius=np.abs(axis)@half
        active &= (projection.min(axis=1)<=radius+1e-9) & (projection.max(axis=1)>=-radius-1e-9)
    return int(active.sum())

def check_cavity(obj, objects):
    """Sample center of named bowl, reject a flat cap; require a reachable bottom."""
    lo, hi = obj['min'], obj['max']
    width = hi-lo
    if min(width[0],width[2]) < .08 or width[1] < .025:
        return False, {'reason':'bowl envelope too small or flat'}
    # Rays over the central part of the actual bowl. Other nearby objects,
    # including a solid counter, are deliberately included as possible blockers.
    origins = [[lo[0]+width[0]*x, hi[1]+.01, lo[2]+width[2]*z] for x in (.4,.5,.6) for z in (.4,.5,.6)]
    relevant = [o['triangles'] for o in objects if np.all(o['max'][[0,2]] >= lo[[0,2]]) and np.all(o['min'][[0,2]] <= hi[[0,2]]) and o['min'][1] <= hi[1]+.011 and o['max'][1] >= lo[1]-.02]
    hits = rays(np.concatenate(relevant), origins, [0,-1,0], width[1]+.04)
    depths = [v-.01 for v in hits if v is not None]
    passed = len(depths) >= 7 and min(depths) > .015 and max(depths) > .03
    return passed, {'ray_count':len(origins),'bottom_hits':len(depths),'depth_m':depths,'bounds':[lo.tolist(),hi.tolist()]}

def report_for(path, route=None):
    report = {'asset':str(path), 'status':'FAIL', 'checks':[], 'limitations':['Offline geometry only; not a full glTF conformance validator, navigation, collision, sanitary compliance, rendering or visual acceptance.', 'Semantic identification depends on exported node names. Missing or ambiguous identification fails rather than guessing.', 'Cavity and contact rays are sampled, not complete surface proofs; route tests triangle surfaces, not solid occupancy or gameplay.', 'Waste pipes are checked for contact, not for a functional U-trap, watertightness or plumbing compliance.']}
    def check(label, passed, detail):
        report['checks'].append({'check':label,'passed':bool(passed),'detail':detail})
    if not path.is_file():
        report['status']='NOT_RUN'; report['reason']='GLB not found'; return report
    raw = path.read_bytes(); report['sha256'] = hashlib.sha256(raw).hexdigest(); report['bytes'] = len(raw)
    audit = Audit(path); result = audit.run(); report['container_audit']=result
    check('GLB accessors, finite values, indices, triangles, images, normals and tangent vectors', result['status']=='passed' and result['statistics'].get('triangles',0)>0 and result['statistics'].get('images',0)>0 and result['statistics'].get('decoded_images')==result['statistics'].get('images'), {'errors':result['errors'],'warnings':result['warnings'],'statistics':result['statistics']})
    if result['status'] != 'passed': return report
    try:
        basis=uv_basis(audit); check('UV-derived tangent basis and handedness', basis['triangles']>0 and not basis['degenerate_uv_triangles'] and not basis['bad_tangent_corners'], basis)
        objects=scene(audit); report['scene_mesh_nodes']=len(objects); report['node_names']=[o['name'] for o in objects]
        walls = [o for o in objects if o['name'] in ('Rear wall', 'Side cutaway')]
        axis_aligned = len(walls) == 2 and all(
            np.all(np.minimum(np.abs(o['triangles']-o['min']), np.abs(o['triangles']-o['max'])) < 1e-6)
            for o in walls)
        overlap = np.minimum(walls[0]['max'], walls[1]['max'])-np.maximum(walls[0]['min'], walls[1]['min']) if len(walls)==2 else np.ones(3)
        check('cutaway wall boxes butt without overlapping coplanar tops',
              axis_aligned and min(overlap) <= 1e-6 and min(overlap) >= -1e-6,
              {'axis_aligned_boxes':axis_aligned,'overlap_xyz_m':overlap.tolist()})
        # Naming is intentionally explicit to avoid accepting an unrelated mesh.
        sinks=selected(objects, ('sink bowl','lavatório bacia','lavatorio bacia','bacia lavatorio','bacia lavatório','sink_bowl','cuba','lavatorio_cuba','lavatorio bowl'))
        toilets=selected(objects, ('toilet bowl','toilet_bowl','vaso bacia','bacia vaso','vaso_bacia','bacia_vaso','vaso bowl'))
        for label, items in [('sink bowls',sinks),('toilet bowls',toilets)]:
            check('two identifiable '+label,len(items)==2,[o['name'] for o in items])
            for obj in items:
                ok,detail=check_cavity(obj,objects); check('recessed open cavity: '+obj['name'],ok,detail)
        floors=selected(objects,('floor','piso'),('drain','ralo','tile','azulejo'))
        feet=selected(objects,('foot','feet','_pe_','_pé_','sapata','stall leg','partition leg','cabine pe','cabine pé'))
        check('identifiable floor and partition feet',len(floors)==1 and len(feet)>=2,{'floors':[o['name'] for o in floors],'feet':[o['name'] for o in feet]})
        if len(floors)==1:
            floor=floors[0]
            for obj in feet+toilets:
                lo,hi=obj['min'],obj['max']; center=(lo+hi)/2
                starts=[[center[0],lo[1]+.03,center[2]]]
                h=rays(floor['triangles'],starts,[0,-1,0],.08)[0]
                check('floor support: '+obj['name'],h is not None and abs(h-.03)<.012,{'downward_hit_m':h})
        counters=selected(objects,('countertop','counter top','bancada','tampo'),('edge','borda'))
        faucets=selected(objects,('faucet base','torneira base','torneira_base','faucet_base'))
        check('identifiable countertop and two faucet bases',len(counters)>=1 and len(faucets)==2,{'counters':[o['name'] for o in counters],'faucets':[o['name'] for o in faucets]})
        if counters:
            all_counter=np.concatenate([o['triangles'] for o in counters])
            for obj in faucets:
                lo,hi=obj['min'],obj['max']; c=(lo+hi)/2
                hit=rays(all_counter,[[c[0],lo[1]+.03,c[2]]],[0,-1,0],.08)[0]
                check('faucet physically meets counter: '+obj['name'],hit is not None and abs(hit-.03)<.012,{'downward_hit_m':hit})
        legs=selected(objects,('counter leg',))
        check('four identifiable counter legs',len(legs)==4,[o['name'] for o in legs])
        if len(floors)==1 and counters:
            for leg in legs:
                lo,hi=leg['min'],leg['max']; c=(lo+hi)/2
                bottom=rays(floors[0]['triangles'],[[c[0],lo[1]+.03,c[2]]],[0,-1,0],.08)[0]
                top=rays(all_counter,[[c[0],hi[1]-.03,c[2]]],[0,1,0],.08)[0]
                check('counter leg meets floor and counter: '+leg['name'],bottom is not None and top is not None and abs(bottom-.03)<.012 and abs(top-.03)<.012,{'floor_hit_m':bottom,'counter_hit_m':top})
        vertical=selected(objects,('sink waste vertical',)); horizontal=selected(objects,('sink waste horizontal',))
        check('two identifiable vertical and horizontal sink waste pipes',len(vertical)==2 and len(horizontal)==2,{'vertical':[o['name'] for o in vertical],'horizontal':[o['name'] for o in horizontal]})
        for sink in sinks:
            c=(sink['min']+sink['max'])/2
            v=[o for o in vertical if o['min'][0]<=c[0]<=o['max'][0] and o['min'][2]<=c[2]<=o['max'][2]]
            h=[o for o in horizontal if o['min'][0]<=c[0]<=o['max'][0] and o['min'][2]<=c[2]<=o['max'][2]+.001]
            detail={'vertical_candidates':[o['name'] for o in v],'horizontal_candidates':[o['name'] for o in h]}; ok=False
            if len(v)==len(h)==1:
                origin=[c[0],sink['min'][1]+.03,c[2]]
                bowl_hit=rays(sink['triangles'],[origin],[0,-1,0],.08)[0]
                pipe_hit=rays(v[0]['triangles'],[origin],[0,-1,0],.08)[0]
                # A transverse line must actually cross both pipes at their joint.
                joint_z=max(h[0]['min'][2],min(c[2]-.01,h[0]['max'][2]-.005))
                joint_y=(h[0]['min'][1]+h[0]['max'][1])/2
                joint_origin=[c[0]-.06,joint_y,joint_z]
                vh=rays(v[0]['triangles'],[joint_origin],[1,0,0],.12)[0]
                hh=rays(h[0]['triangles'],[joint_origin],[1,0,0],.12)[0]
                ok=bowl_hit is not None and pipe_hit is not None and abs(bowl_hit-pipe_hit)<.012 and vh is not None and hh is not None
                detail.update({'bowl_hit_m':bowl_hit,'vertical_top_hit_m':pipe_hit,'joint_vertical_hit_m':vh,'joint_horizontal_hit_m':hh})
            check('sink waste meets bowl and horizontal pipe: '+sink['name'],ok,detail)
        doors=selected(objects,('door','porta'),('handle','hinge','frame','dobrad','puxador','batente'))
        check('two identifiable static door panels',len(doors)==2,[o['name'] for o in doors])
        # Compare actual horizontal panel long-axis orientation; rotated doors are not merely labeled open.
        if len(doors)==2:
            angles=[]
            for door in doors:
                pts=door['triangles'].reshape(-1,3)[:,[0,2]]
                eigval,eigvec=np.linalg.eigh(np.cov(pts.T)); axis=eigvec[:,-1]
                angles.append(axis)
            angle=math.degrees(math.acos(min(1,abs(float(angles[0]@angles[1])))))
            check('door panels have different open/closed orientations',angle>=35,{'relative_angle_degrees':angle})
            if route is None:
                check('open door route sampled',False,'NOT RUN: provide --route X1 Y1 Z1 X2 Y2 Z2 WIDTH HEIGHT in glTF world coordinates')
            else:
                start=np.array(route[:3],float); end=np.array(route[3:6],float); width,height=route[6:]
                direction=end-start; length=float(np.linalg.norm(direction))
                if length < .1 or width <= 0 or height <= 0 or abs(direction[1]) > 1e-6:
                    raise ValueError('route requires horizontal nonzero segment and positive width/height')
                side=np.cross([0,1,0],direction/length)
                origins=[start+side*x+np.array([0,y,0]) for x in np.linspace(-width/2,width/2,5) for y in np.linspace(.05,height,5)]
                triangles=np.concatenate([o['triangles'] for o in objects])
                hits=rays(triangles,origins,direction,length)
                check('open door route sampled',all(h is None for h in hits),{'start':start.tolist(),'end':end.tolist(),'width':width,'height':height,'rays':len(hits),'blocked':sum(h is not None for h in hits),'hit_distances':hits})
                # Build coordinates: x opening (-1.25,-.10), Blender y=.15 -> glTF z=-.15.
                # Restrict to an axis-aligned crossing so the exact swept box is tested.
                crossing=bool(abs(direction[0])<1e-8 and min(start[2],end[2])<-.15<max(start[2],end[2]) and start[0]-width/2> -1.25 and start[0]+width/2<-.10)
                if crossing:
                    center=(start+end)/2+np.array([0,(height+.05)/2,0])
                    half=np.array([width/2,(height-.05)/2,abs(direction[2])/2])
                    intersecting=[{'node':o['name'],'triangles':n} for o in objects if (n:=triangle_box_intersections(o['triangles'],center,half))]
                else: intersecting=[]
                check('open doorway swept volume triangle intersections',crossing and height>.05 and not intersecting,{'crosses_authored_opening':crossing,'intersections':intersecting,'opening_source':'build.py front posts x=-1.25,-.10; front y=.15; export_yup','vertical_interval_m':[float(start[1]+.05),float(start[1]+height)]})
    except Exception as exc:
        check('geometry inspection completed',False,{'error':str(exc),'traceback':traceback.format_exc()})
    report['status']='PASS' if report['checks'] and all(c['passed'] for c in report['checks']) else 'FAIL'
    return report

def self_test():
    # Two triangles make a horizontal surface; test hits, misses, positive t and limit.
    tri=np.array([[[0,0,0],[1,0,0],[1,0,1]],[[0,0,0],[1,0,1],[0,0,1]]],float)
    h=rays(tri,[[.5,1,.5],[2,1,2],[.5,-1,.5]],[0,-1,0],2)
    assert h[0] is not None and abs(h[0]-1)<1e-9 and h[1:] == [None,None],h
    assert rays(tri,[[.5,1,.5]],[0,-1,0],.5)==[None]
    # A real bottom is deeper than the rim; adding a cap must reject it.
    floor=np.array([[[-.5,0,-.5],[.5,0,-.5],[.5,0,.5]],[[-.5,0,-.5],[.5,0,.5],[-.5,0,.5]]])
    obj={'name':'bowl','min':np.array([-.5,0.,-.5]),'max':np.array([.5,.2,.5]),'triangles':floor}
    assert check_cavity(obj,[obj])[0]
    cap={'name':'cap','min':np.array([-.5,.2,-.5]),'max':np.array([.5,.2,.5]),'triangles':floor+np.array([0,.2,0])}
    assert not check_cavity(obj,[obj,cap])[0]
    assert triangle_box_intersections(tri,np.array([.5,0,.5]),np.array([.1,.1,.1]))==2
    assert triangle_box_intersections(tri,np.array([2.,0,2]),np.array([.1,.1,.1]))==0
    print('Self-test PASS: rays hit/miss/range; recessed cavity passes, capped cavity fails; triangle-box hit/miss.')

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('glb',nargs='?',type=Path,default=MODEL); parser.add_argument('--self-test',action='store_true'); parser.add_argument('--route',nargs=8,type=float,metavar=('X1','Y1','Z1','X2','Y2','Z2','WIDTH','HEIGHT')); args=parser.parse_args()
    if args.self_test: self_test(); return 0
    try: report=report_for(args.glb,args.route)
    except Exception as exc: report={'asset':str(args.glb),'status':'FAIL','error':str(exc),'traceback':traceback.format_exc()}
    REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(report['status'],report.get('reason',''), 'checks:',sum(c['passed'] for c in report.get('checks',[])),'/',len(report.get('checks',[])))
    print('Report:',REPORT)
    return 0 if report['status']=='PASS' else 1
if __name__=='__main__': sys.exit(main())
