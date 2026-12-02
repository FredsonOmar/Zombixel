"""Independent revision-03 geometry audit; no builder routines are imported."""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, hashlib, importlib.util, itertools, json, math, sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
TOL=1e-8

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def read_scene(path):
    g=load('geometry_common_02',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
    parser=g.load('geometry_parser_02',ROOT/'ferramentas/fuel_station/validate.py')
    matrices=g.load('geometry_matrix_02',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    a=parser.Audit(path); r=a.run()
    # Tangent defects are outside this independent POSITION/topology gate, not hidden.
    other=[e for e in r['errors'] if 'invalid tangent vectors or handedness' not in e]
    if other or r['warnings']: raise ValueError(str({'errors':other,'warnings':r['warnings']}))
    nodes=[]; seen=set()
    def visit(i,parent):
        if i in seen: raise ValueError('cyclic or shared scene node')
        seen.add(i); n=a.doc['nodes'][i]; matrix=parent@matrices.local_matrix(n)
        if not np.isfinite(matrix).all() or np.linalg.det(matrix[:3,:3])<=1e-12: raise ValueError('invalid transform')
        if 'mesh' in n:
            primitives=[]
            for p in a.doc['meshes'][n['mesh']]['primitives']:
                if p.get('mode',4)!=4: raise ValueError('non-triangular primitive')
                points=np.asarray(a.accessor(p['attributes']['POSITION'])[1],float)@matrix[:3,:3].T+matrix[:3,3]
                points=points[:,[0,2,1]]*[1,-1,1]
                indices=np.asarray(a.accessor(p['indices'])[1],int).reshape(-1) if 'indices' in p else np.arange(len(points))
                material=p.get('material'); name=a.doc['materials'][material].get('name') if material is not None else None
                primitives.append((name,points[indices.reshape(-1,3)]))
            nodes.append((n.get('name','').lower(),primitives))
        for c in n.get('children',[]): visit(c,matrix)
    for i in a.doc['scenes'][a.doc.get('scene',0)]['nodes']: visit(i,np.eye(4))
    return nodes,r['errors']

def nominal(part):
    vertices=[]
    for s in part['sections']:
        x,y,z=s['center']
        for j in range(8):
            phi=2*math.pi*j/8
            vertices.append((x,y+s['radius_y']*math.cos(phi),z+s['radius_z']*math.sin(phi)))
    faces=[]
    for k in range(24):
        for j in range(8):
            a=k*8+j; b=k*8+(j+1)%8; c=b+8; d=a+8
            faces.extend(((a,b,c),(a,c,d)))
    for j in range(1,7): faces.extend(((0,j+1,j),(192,192+j,192+j+1)))
    return np.array(vertices),np.array(faces,dtype=int)

def key(t):
    t=tuple(map(int,t)); return min(t,t[1:]+t[:1],t[2:]+t[:2])

def shape(part,primitives,materials):
    v,expected=nominal(part); faces=np.concatenate([p[1] for p in primitives]) if primitives else np.empty((0,3,3))
    errors=[]; role=materials[part['material_role']]['name']
    if not primitives or any(p[0]!=role for p in primitives): errors.append('primitive material role')
    if not np.isfinite(faces).all(): return {'passed':False,'errors':['nonfinite positions']}
    # Chunked nearest-nominal matching avoids tolerance-sized grid boundary artifacts.
    flat=faces.reshape(-1,3); ids=[]; maxerr=0.
    for block in np.array_split(flat,max(1,(len(flat)+255)//256)):
        if not len(block): continue
        distances=np.sum((block[:,None,:]-v[None,:,:])**2,axis=2); ix=np.argmin(distances,axis=1)
        ids.extend(ix.tolist()); maxerr=max(maxerr,float(np.sqrt(distances[np.arange(len(ix)),ix].max())))
    ids=np.array(ids,dtype=int).reshape(-1,3)
    actual=Counter(key(t) for t in ids); required=Counter(key(t) for t in expected)
    missing=sum((required-actual).values()); extra=sum((actual-required).values())
    if maxerr>TOL or missing or extra: errors.append('nominal oriented triangles or positions')
    edges=Counter(); adjacency=defaultdict(set)
    for tri in ids:
        for a,b in zip(tri,np.roll(tri,-1)):
            a=int(a);b=int(b);edges[(a,b)]+=1;adjacency[a].add(b);adjacency[b].add(a)
    undirected={tuple(sorted(e)) for e in edges}; bad=sum(edges[(a,b)]!=1 or edges[(b,a)]!=1 for a,b in undirected)
    used=set(ids.flatten().tolist()); components=0; remaining=set(used)
    while remaining:
        components+=1; stack=[remaining.pop()]
        while stack:
            for n in adjacency[stack.pop()]:
                if n in remaining: remaining.remove(n);stack.append(n)
    euler=len(used)-len(undirected)+len(ids)
    volume=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6) if len(faces) else 0.
    if bad or components!=1 or euler!=2 or volume<=0 or len(used)!=200: errors.append('welded outward genus-zero topology')
    return {'passed':not errors,'errors':errors,'triangles':len(faces),'max_position_error_m':maxerr,'missing_oriented_triangles':missing,'extra_oriented_triangles':extra,'welded_vertices':len(used),'bad_oriented_edges':bad,'components':components,'euler':euler,'signed_volume_m3':volume}

def separation(parts):
    rows=[]
    for a,b in itertools.combinations(parts,2):
        minimum=float('inf');tested=0
        for s,t in zip(a['sections'],a['sections'][1:]):
            for u,v in zip(b['sections'],b['sections'][1:]):
                lo=max(s['center'][0],u['center'][0]);hi=min(t['center'][0],v['center'][0])
                if lo>hi:continue
                axis_bounds=[]
                for axis,radius_key in ((1,'radius_y'),(2,'radius_z')):
                    def value(p,q,x):return p['center'][axis]+(q['center'][axis]-p['center'][axis])*(x-p['center'][0])/(q['center'][0]-p['center'][0])
                    d0=value(u,v,lo)-value(s,t,lo);d1=value(u,v,hi)-value(s,t,hi)
                    gap=0. if d0*d1<=0 else min(abs(d0),abs(d1))
                    axis_bounds.append(gap-max(s[radius_key],t[radius_key])-max(u[radius_key],v[radius_key]))
                minimum=min(minimum,max(axis_bounds));tested+=1
        rows.append({'pieces':[a['name'],b['name']],'overlapping_x_segment_pairs':tested,'conservative_gap_m':minimum if tested else None,'passed':bool(not tested or minimum>2*TOL)})
    return rows

def inspect(nodes,spec):
    parts=spec['parts']; names=[p['name'] for p in parts]; by=dict(nodes); errors=[]
    if len(parts)!=64 or spec['cross_vertices']!=8 or any(len(p['sections'])!=25 for p in parts): errors.append('nominal dimensions')
    if len(nodes)!=64 or len(by)!=64 or set(by)!=set(names): errors.append('scene strand identities')
    strands={p['name']:shape(p,by[p['name']],spec['materials']) for p in parts if p['name'] in by}
    if not all(s['passed'] for s in strands.values()): errors.append('strand geometry')
    # Separation is valid for exported surfaces only after complete nominal matching.
    faces=np.concatenate([f for name,prim in nodes for mat,f in prim]) if nodes else np.empty((0,3,3))
    dimensions=(faces.max(axis=(0,1))-faces.min(axis=(0,1))).tolist() if len(faces) else []
    datum=float(faces[:,:,2].min()) if len(faces) else None
    if datum is None or abs(datum)>TOL:errors.append('global group datum')
    matched=not errors
    pairs=separation(parts) if matched else []
    if matched and (len(pairs)!=2016 or not all(p['passed'] for p in pairs)): errors.append('conservative pair separation')
    return {'passed':not errors,'errors':errors,'strands':strands,'separation_computed_after_match':matched,'separation_pairs':pairs,'dimensions_artist_m':dimensions,'global_minimum_z_m':datum,'tolerance_m':TOL,'limitations':['Geometry only; tangent defects separately reported, not accepted. Global group datum only, layered individual fibers need not touch ground; no contact/strength/stability claim.','Conservative Y-or-Z bounds on all overlapping piecewise-linear X segments; no claims of physics, engine import or appearance.']}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('glb',type=Path);ap.add_argument('--report',type=Path);args=ap.parse_args()
    out={'passed':False,'errors':[]}
    try:
        spec=json.loads((HERE/'nominal.json').read_text(encoding='utf8'));nodes,tangent=read_scene(args.glb);out=inspect(nodes,spec)
        out['sha256']=hashlib.sha256(args.glb.read_bytes()).hexdigest();out['nominal_sha256']=hashlib.sha256((HERE/'nominal.json').read_bytes()).hexdigest();out['excluded_tangent_errors']=tangent
    except Exception as e: out['errors'].append(type(e).__name__+': '+str(e))
    text=json.dumps(out,indent=2,allow_nan=False)
    if args.report: args.report.write_text(text+'\n',encoding='utf8')
    print(json.dumps({'passed':out['passed'],'errors':out['errors'],'sha256':out.get('sha256'),'pair_count':len(out.get('separation_pairs',[])),'report':str(args.report)}))
    return 0 if out['passed'] else 1
if __name__=='__main__': sys.exit(main())