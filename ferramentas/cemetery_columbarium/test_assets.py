#!/usr/bin/env python3
"""Independent sampled geometric GLB audit. Run: python test_assets.py [--model PATH].
Coordinates are glTF Y-up, front +Z. Samples do not certify collision or stability.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('glb_validation', ROOT / 'ferramentas/soviet_housing/validate.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
DEFAULT = ROOT / 'output/cemetery-columbarium/round-a/columbario_alvenaria.glb'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def matrix(node):
    if 'matrix' in node:
        require(not any(k in node for k in ('translation', 'rotation', 'scale')), 'matrix and TRS both present')
        m = np.asarray(node['matrix'], float).reshape(4, 4, order='F')
    else:
        x, y, z, w = node.get('rotation', [0, 0, 0, 1])
        require(abs(x*x+y*y+z*z+w*w-1) < 1e-4, 'invalid rotation')
        r = np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w], [2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w], [2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
        m = np.eye(4); m[:3,:3] = r @ np.diag(node.get('scale', [1,1,1])); m[:3,3] = node.get('translation', [0,0,0])
    require(np.isfinite(m).all() and abs(np.linalg.det(m[:3,:3])) > 1e-12 and np.allclose(m[3], [0,0,0,1]), 'invalid/singular transform')
    return m


def extract(audit, measurements):
    doc = audit.doc; objects = []; seen = set(); uv_triangles = 0; tangents_checked = 0
    def visit(idx, parent):
        nonlocal uv_triangles, tangents_checked
        require(idx not in seen and 0 <= idx < len(doc['nodes']), 'cyclic or multiply parented node')
        seen.add(idx); node = doc['nodes'][idx]; transform = parent @ matrix(node)
        require('skin' not in node and 'weights' not in node, 'deformation unsupported')
        if 'mesh' in node:
            mesh = doc['meshes'][node['mesh']]; triangles = []; volume = 0
            for prim in mesh['primitives']:
                require(prim.get('mode',4) == 4 and not prim.get('targets'), 'non-static triangles unsupported')
                at = prim['attributes']; require('NORMAL' in at and 'TEXCOORD_0' in at, 'missing normals or UV0')
                p = np.asarray(audit.accessor(at['POSITION'])[1], float)
                n = np.asarray(audit.accessor(at['NORMAL'])[1], float)
                uv = np.asarray(audit.accessor(at['TEXCOORD_0'])[1], float)
                require(len(p)==len(n)==len(uv) and np.isfinite(p).all() and np.isfinite(n).all() and np.isfinite(uv).all(), 'invalid vertex attributes')
                require(np.all(np.abs(np.linalg.norm(n,axis=1)-1)<.01), 'non-unit normals')
                ids = np.asarray(audit.accessor(prim['indices'])[1], int).ravel() if 'indices' in prim else np.arange(len(p))
                require(len(ids)>0 and len(ids)%3==0 and ids.min()>=0 and ids.max()<len(p), 'invalid triangle indices')
                faces = ids.reshape(-1,3); pt = p[faces]; u = uv[faces]
                e1 = pt[:,1]-pt[:,0]; e2 = pt[:,2]-pt[:,0]; cross = np.cross(e1,e2)
                require(np.all(np.linalg.norm(cross,axis=1)>1e-10), 'degenerate triangle')
                require(np.all(np.einsum('ij,ij->i',cross,n[faces].mean(axis=1))>1e-10), 'normal/winding disagreement')
                du1 = u[:,1]-u[:,0]; du2 = u[:,2]-u[:,0]; det = du1[:,0]*du2[:,1]-du1[:,1]*du2[:,0]
                require(np.all(np.abs(det)>1e-12), 'degenerate UV triangles')
                uv_triangles += len(faces)
                if 'TANGENT' in at:
                    t = np.asarray(audit.accessor(at['TANGENT'])[1],float)
                    require(t.shape==(len(p),4) and np.isfinite(t).all(), 'invalid tangent shape/values')
                    require(np.all(np.abs(np.linalg.norm(t[:,:3],axis=1)-1)<.02) and np.all(np.abs(np.sum(t[:,:3]*n,axis=1))<.02) and np.all(np.isin(t[:,3],[-1,1])), 'invalid tangent basis')
                    td = (e1*du2[:,1,None]-e2*du1[:,1,None])/det[:,None]
                    bd = (e2*du1[:,0,None]-e1*du2[:,0,None])/det[:,None]
                    for j in range(3):
                        nv=n[faces[:,j]]; tv=t[faces[:,j],:3]; projected=td-nv*np.sum(td*nv,axis=1)[:,None]
                        require(np.all(np.sum(projected*tv,axis=1)>1e-9) and np.all(np.sum(np.cross(nv,tv)*bd,axis=1)*t[faces[:,j],3]>1e-9), 'tangent UV direction/handedness mismatch')
                    tangents_checked += len(p)
                else:
                    material = doc.get('materials',[])[prim['material']] if 'material' in prim else {}
                    require('normalTexture' not in material, 'normal-mapped material lacks tangents')
                wp = (np.c_[p,np.ones(len(p))] @ transform.T)[:,:3]; tr = wp[faces]
                triangles.extend(tr); volume += np.einsum('ij,ij->i',tr[:,0],np.cross(tr[:,1],tr[:,2])).sum()/6
            tris = np.asarray(triangles); require(np.isfinite(volume), 'non-finite signed mesh volume')
            objects.append({'name':node.get('name','') or mesh.get('name',''), 'tri':tris, 'volume':float(volume), 'node':idx})
        for child in node.get('children',[]): visit(child, transform)
    for node in doc['scenes'][doc.get('scene',0)]['nodes']: visit(node,np.eye(4))
    require(objects, 'empty scene')
    measurements.update(uv_triangles=uv_triangles, tangent_vertices_checked=tangents_checked, tangent_status='checked' if tangents_checked else 'absent; no normal map, runtime generation not tested')
    return objects


def hits(tris, axis, a, b):
    other = [i for i in range(3) if i != axis]; t=tris[:,:,other]; v=t[:,1]-t[:,0]; w=t[:,2]-t[:,0]; q=np.array([a,b])-t[:,0]
    d=v[:,0]*w[:,1]-v[:,1]*w[:,0]; mask=np.abs(d)>1e-12; safe=np.where(mask,d,1)
    u=(q[:,0]*w[:,1]-q[:,1]*w[:,0])/safe; z=(v[:,0]*q[:,1]-v[:,1]*q[:,0])/safe
    mask &= (u>=-1e-8)&(z>=-1e-8)&(u+z<=1+1e-8)
    return tris[mask,0,axis]+u[mask]*(tris[mask,1,axis]-tris[mask,0,axis])+z[mask]*(tris[mask,2,axis]-tris[mask,0,axis])


def geometry(objects):
    by = {o['name']:o for o in objects}
    def select(prefix, count):
        found=[o for o in objects if o['name'].startswith(prefix)]
        require(len(found)==count, f'{prefix}: expected {count}, found {len(found)}')
        return found
    base=select('Base apoiada',1)[0]; back=select('Parede traseira',1)[0]; piers=select('Montante',5); shelves=select('Prateleira',16); plates=select('Placa lisa',6); cap=select('Capeamento',1)[0]
    require(len(objects)==30, f'unexpected scene mesh instance count {len(objects)}')
    alltri=np.concatenate([o['tri'] for o in objects]); bounds=np.array([alltri.min(axis=(0,1)),alltri.max(axis=(0,1))])
    require(abs(bounds[0,1])<.002, 'base not on ground')
    require(np.all(np.abs((bounds[1]-bounds[0])-[3.28,2.72,.84])<.03), 'unexpected world dimensions')
    rays=[]
    for row in range(3):
        for col in range(4):
            x=-1.095+.73*col; y=.615+.75*row; closed=(row+col)%2==0
            for dx in [-.12,0,.12]:
                for dy in [-.12,0,.12]:
                    h=hits(alltri,2,x+dx,y+dy); front=h[(h>.32)&(h<.36)]; cavity=h[(h>-.15)&(h<.30)]; rear=h[(h>-.34)&(h<-.19)]
                    require(len(rear)>0, f'cell {row+1}-{col+1}: missing rear wall')
                    require((len(front)>0) if closed else (len(front)==0 and len(cavity)==0), f'cell {row+1}-{col+1}: incorrect front/recess')
            rays.append({'row':row+1,'column':col+1,'kind':'closed' if closed else 'open','samples':9})
    # Sample real upward surface heights, not AABBs. At x positions under piers,
    # compare supporting top against target underside (1 mm tolerance).
    support=np.concatenate([o['tri'] for o in [back]+piers+shelves]); contacts=[]
    for label, upper, lower in [('wall/base',support,base['tri']),('cap/wall',cap['tri'],support)]:
        matched=0
        for x in [-1.46,-.73,0,.73,1.46]:
            for z in [-.1,0,.1]:
                uh=hits(upper,1,x,z); lh=hits(lower,1,x,z)
                if len(uh) and len(lh) and abs(min(uh)-max(lh))<.001: matched+=1
        require(matched>=3, f'{label}: insufficient sampled contact ({matched}/15)')
        contacts.append({'interface':label,'hits':matched,'samples':15,'tolerance_m':.001})
    # Each plaque's rear face contacts two pier front edges; verify triangles at
    # both edge midpoints against actual support geometry.
    for plate in plates:
        t=plate['tri']; lo=t.min(axis=(0,1)); hi=t.max(axis=(0,1)); y=(lo[1]+hi[1])/2
        for px, sx in [(lo[0]+.02,lo[0]+.02),(hi[0]-.02,hi[0]-.02)]:
            ph=hits(t,2,px,y); sh=hits(support,2,sx,y)
            require(len(ph)>0 and len(sh)>0 and abs(min(ph)-max(sh))<.001, plate['name']+': missing edge support')
    return {'bounds':bounds.tolist(),'instances':len(objects),'triangles':len(alltri),'volumes':{o['name']:o['volume'] for o in objects},'cells':rays,'contacts':contacts,'plaque_edges_checked':12}


def topology(obj):
    # Weld coincident positions on a 1 micrometre quantization grid; then find
    # face-connected shells and audit directed edge incidence per shell.
    tri = obj['tri']; coords = np.rint(tri.reshape(-1, 3) / 1e-6).astype(np.int64)
    _, ids = np.unique(coords, axis=0, return_inverse=True); faces = ids.reshape(-1, 3)
    parent = list(range(len(faces))); edges = {}
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, f in enumerate(faces):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            key = tuple(sorted((int(a), int(b))))
            edges.setdefault(key, []).append((i, int(a), int(b)))
    for uses in edges.values():
        for item in uses[1:]: parent[root(item[0])] = root(uses[0][0])
    groups = {}
    for i in range(len(faces)): groups.setdefault(root(i), []).append(i)
    shells = []
    for indices in groups.values():
        subset = set(indices); relevant = [v for v in edges.values() if v[0][0] in subset]
        boundary = sum(len(v) == 1 for v in relevant)
        nonmanifold = sum(len(v) > 2 or v[0][1] == v[0][2] for v in relevant)
        bad_orientation = sum(len(v) == 2 and v[0][1:] != v[1][1:][::-1] for v in relevant)
        t = tri[indices]; origin = t[0, 0]; q = t - origin
        volume = float(np.einsum('ij,ij->i', q[:,0], np.cross(q[:,1], q[:,2])).sum()/6)
        shells.append({'triangles':len(indices), 'boundary_edges':boundary, 'nonmanifold_edges':nonmanifold,
                       'orientation_errors':bad_orientation, 'signed_volume_m3':volume,
                       'passed':boundary == 0 and nonmanifold == 0 and bad_orientation == 0 and volume > 1e-10})
    return {'name':obj['name'], 'shells':shells, 'passed':all(s['passed'] for s in shells)}


def pair_contact(a, b):
    # Compare actual sampled triangle surfaces on all three axes; projected
    # overlap must have positive area. Record interval overlap separately.
    ta, tb = a['tri'], b['tri']; amin=ta.min(axis=(0,1)); amax=ta.max(axis=(0,1)); bmin=tb.min(axis=(0,1)); bmax=tb.max(axis=(0,1))
    best = None; max_penetration = 0.0
    for axis in range(3):
        other = [i for i in range(3) if i != axis]
        lo = np.maximum(amin[other], bmin[other]); hi = np.minimum(amax[other], bmax[other])
        if np.any(hi-lo <= 1e-6): continue
        matches = 0; sampled = 0
        for u in (np.arange(5)+.5)/5:
            for v in (np.arange(5)+.5)/5:
                p = lo + (hi-lo)*[u,v]; ha=hits(ta,axis,*p); hb=hits(tb,axis,*p)
                if not len(ha) or not len(hb): continue
                sampled += 1; al,ah=float(min(ha)),float(max(ha)); bl,bh=float(min(hb)),float(max(hb))
                penetration = min(ah,bh)-max(al,bl)
                max_penetration = max(max_penetration, penetration)
                if min(abs(ah-bl),abs(bh-al)) <= .0005 and penetration <= .0005: matches += 1
        if matches and (best is None or matches > best['matches']):
            best={'axis':axis,'matches':matches,'samples':25,'projected_area_m2':float(np.prod(hi-lo)), 'estimated_contact_area_m2':float(np.prod(hi-lo)*matches/25)}
    return {'contact':best, 'sampled_interval_overlap_m':max_penetration}


def contact_audit(objects):
    by={o['name']:o for o in objects}; names=list(by); pairs={}; overlaps=[]
    for i, a in enumerate(names):
        for b in names[i+1:]:
            result=pair_contact(by[a],by[b]); pairs[(a,b)]=result
            if result['sampled_interval_overlap_m'] > .0005:
                overlaps.append({'a':a,'b':b,'sampled_interval_overlap_m':result['sampled_interval_overlap_m']})
    def named(prefix): return [n for n in names if n.startswith(prefix)]
    base=named('Base apoiada')[0]; back=named('Parede traseira')[0]; cap=named('Capeamento')[0]
    piers=sorted(named('Montante')); shelves=sorted(named('Prateleira')); plates=sorted(named('Placa lisa'))
    expected=[(n,base,'base') for n in [back]+piers+[s for s in shelves if s.startswith('Prateleira 01-')]]
    expected += [(cap,n,'cap') for n in [back]+piers]
    for shelf in shelves:
        col=int(shelf.rsplit('-',1)[1])-1
        expected += [(shelf,piers[col],'shelf/pier'),(shelf,piers[col+1],'shelf/pier'),(shelf,back,'shelf/back')]
    for plate in plates:
        col=int(plate.rsplit(' ',1)[1].split('-')[1])-1
        expected += [(plate,piers[col], 'plaque/pier'),(plate,piers[col+1], 'plaque/pier')]
    def lookup(a,b): return pairs.get((a,b),pairs.get((b,a)))
    edges=[]; controls=[]
    for upper, support, role in expected:
        result=lookup(upper,support); contact=result['contact']; passed=contact is not None
        edges.append({'piece':upper,'support':support,'role':role,'passed':passed,**result})
        # Remove exactly the designated support, not merely another scene node.
        remaining={n:o for n,o in by.items() if n != support}
        def edge_present(scene):
            return upper in scene and support in scene and pair_contact(scene[upper], scene[support])['contact'] is not None
        removed_detected = (not edge_present(remaining)) if passed else None
        if passed:
            axis=contact['axis']; t=by[upper]['tri']; s=by[support]['tri']
            delta=np.zeros(3); delta[axis]=.002 if t[:,:,axis].mean() >= s[:,:,axis].mean() else -.002
            moved=dict(by[upper]); moved['tri']=t+delta
            move_detected=pair_contact(moved,by[support])['contact'] is None
        else: move_detected=None
        controls.append({'piece':upper,'support':support,'move_2mm_detected':move_detected,'remove_specific_support_detected':removed_detected,
                         'move_status':'tested' if passed else 'inconclusive: baseline has no contact'})
    return {'expected_edges':edges, 'observed_edges':[{'a':a,'b':b,**r['contact']} for (a,b),r in pairs.items() if r['contact']],
            'overlaps':overlaps,'controls':controls,
            'passed':all(e['passed'] for e in edges) and not overlaps and all(c['move_2mm_detected'] is True and c['remove_specific_support_detected'] for c in controls)}


def run(path):
    report={'passed':False,'sha256':None,'tests':1,'measurements':{},'errors':[], 'limitations':['Finite 5x5 axis-projected triangle rays per pair, not exhaustive; interval overlap uses extrema and can misclassify concave/disconnected geometry.', 'Contacts require positive projected sampled area and 0.5 mm endpoint tolerance; edge-only contact is rejected.', 'Topological weld uses a 1 micrometre quantization grid; nearby vertices across grid boundaries may remain separate. Self-intersections are not tested.', 'Support roles are asset-specific assumptions; contacts do not prove structural stability, fasteners, physics, rendering or engine import.', 'Controls for absent baseline contacts are inconclusive; removal checks the designated graph edge, not alternate load paths.', 'Legacy plaque-edge sampling is retained as a separate weaker check and cannot override the graph.', 'Absent tangents are not tested for runtime generation.']}
    try:
        report['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        audit=validator.Audit(path); parsed=audit.run(); report['tests']+=1
        report['measurements']['parser_statistics']=parsed['statistics']; report['measurements']['parser_warnings']=parsed['warnings']
        require(not parsed['errors'], 'GLB validator: '+str(parsed['errors']))
        objects=extract(audit,report['measurements']); report['tests']+=1
        topology_results=[topology(o) for o in objects]; report['measurements']['topology']=topology_results; report['tests']+=len(topology_results)
        graph=contact_audit(objects); report['measurements']['contact_graph']=graph; report['tests']+=len(graph['expected_edges'])+2*len(graph['controls'])
        if not all(t['passed'] for t in topology_results): report['errors'].append('Topology or positive shell volume failed')
        if not graph['passed']: report['errors'].append('Individual contact graph, interference, or its negative controls failed')
        report['measurements'].update(geometry(objects)); report['tests']+=1
        controls={}
        for label,prefix in [('missing_base','Base apoiada'),('missing_cap','Capeamento'),('missing_back','Parede traseira'),('missing_plaque','Placa lisa'),('missing_pier','Montante'),('missing_shelf','Prateleira')]:
            victim=next(o for o in objects if o['name'].startswith(prefix)); altered=[o for o in objects if o is not victim]
            try: geometry(altered); controls[label]=False
            except ValueError: controls[label]=True
            report['tests']+=1
        # Reposition one closed facade plate into an open cell without changing
        # names or counts; this specifically tests the open-cavity ray check.
        plate=next(o for o in objects if o['name']=='Placa lisa 1-1')
        blocker=dict(plate); blocker['tri']=np.concatenate([plate['tri'],plate['tri']+np.array([.73,0,0])])
        try: geometry([blocker if o is plate else o for o in objects]); controls['blocked_open_cell']=False
        except ValueError as exc: controls['blocked_open_cell']='incorrect front/recess' in str(exc)
        report['tests']+=1
        report['measurements']['negative_controls']=controls
        require(all(controls.values()), 'negative control escaped detection')
        report['passed']=not report['errors']
    except Exception as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
    return report


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--model',type=Path,default=DEFAULT); args=parser.parse_args()
    result=run(args.model); print(json.dumps(result,ensure_ascii=False,indent=2)); return 0 if result['passed'] else 1

if __name__=='__main__': sys.exit(main())
