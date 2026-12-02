"""Structural checks against indexed triangles in the active exported glTF scene.

Coordinates are glTF Y-up, with the front at positive Z. Coverage uses ray
intersection with actual triangles, not the bounding boxes used for contacts.
Distances are in metres; 2 cm contact tolerance accommodates authored offsets.
"""
import math
import re
import numpy as np


def audit(a):
    doc = a.doc
    objects = {}
    errors = []
    checks = []
    seen = set()

    def visit(i, parent):
        if i in seen:
            raise ValueError(f'node {i} visited twice or cyclic scene')
        seen.add(i)
        node = doc['nodes'][i]
        if 'matrix' in node:
            m = np.array(node['matrix'], dtype=float).reshape(4, 4).T
        else:
            x, y, z, w = node.get('rotation', [0, 0, 0, 1])
            r = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                          [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                          [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
            m = np.eye(4); m[:3,:3] = r @ np.diag(node.get('scale', [1,1,1])); m[:3,3] = node.get('translation', [0,0,0])
        m = parent @ m
        if 'mesh' in node:
            triangles = []
            for p in doc['meshes'][node['mesh']]['primitives']:
                if p.get('mode', 4) != 4 or 'indices' not in p:
                    raise ValueError('structural mesh must have indexed triangles')
                pts = np.asarray(a.accessor(p['attributes']['POSITION']), dtype=float)
                pts = (m @ np.c_[pts, np.ones(len(pts))].T).T[:,:3]
                indices = np.asarray(a.accessor(p['indices']), dtype=int).reshape(-1,3)
                triangles.extend(pts[indices])
            tri = np.asarray(triangles)
            if not len(tri): raise ValueError('empty mesh')
            name = node.get('name', '')
            objects.setdefault(re.sub(r'\.\d{3}$', '', name), []).append((name, tri, tri.min(axis=(0,1)), tri.max(axis=(0,1))))
        for child in node.get('children', []): visit(child, m)
    for i in doc['scenes'][doc.get('scene', 0)]['nodes']: visit(i, np.eye(4))

    def group(name, count):
        g = objects.get(name, [])
        check(len(g) == count, f'{name}: expected {count}, got {len(g)}')
        return g
    def check(ok, text):
        checks.append(text)
        if not ok: errors.append(text)
    def distance(a, b):
        return float(np.linalg.norm(np.maximum(0, np.maximum(a[2]-b[3], b[2]-a[3]))))
    def contacts(subjects, supports, label, tol=.021):
        for o in subjects:
            d = min((distance(o, s) for s in supports), default=math.inf)
            check(d <= tol, f'{label}: {o[0]} nearest bounding-box distance {d:.4f} m (limit {tol:.3f})')
    def hit(tri, axis, u, v):
        # Barycentric projected triangle containment, including edges.
        dims = [d for d in range(3) if d != axis]
        p = np.array([u, v])
        hits = []
        for t in tri:
            q = t[:,dims]; ab=q[1]-q[0]; ac=q[2]-q[0]; ap=p-q[0]
            det=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(det)<1e-10: continue
            b=(ap[0]*ac[1]-ap[1]*ac[0])/det; c=(ab[0]*ap[1]-ab[1]*ap[0])/det
            if b>=-1e-7 and c>=-1e-7 and b+c<=1+1e-7:
                hits.append(float(t[0,axis]+b*(t[1,axis]-t[0,axis])+c*(t[2,axis]-t[0,axis])))
        return hits

    foundation=group('Fundacao',1); endwalls=group('Parede empena',2); sidewalls=group('Parede lateral',2)
    gables=group('Empena preenchida',2); roof=group('Agua telhado',2); ridge=group('Cumeeira',1)
    doors=group('Folha portao',2); frames=group('Marco portao',2); lintel=group('Verga portao',1)
    hinges=group('Dobradiça chapa',4); handles=group('Puxador',2); latch=group('Fecho central',1)
    gutters=group('Calha',2); pipes=group('Condutor',2); connections=group('Ligacao condutor',2)
    contacts(endwalls+sidewalls, foundation, 'wall/foundation')
    contacts(gables,endwalls,'gable/wall')
    boards=group('Tabua frontal',70)
    contacts(doors,boards,'door/boards')
    contacts(frames,boards,'doorframe/boards'); contacts(lintel,boards,'lintel/boards')
    contacts(hinges,doors,'hinge/door'); contacts(hinges,frames,'hinge/frame')
    contacts(handles,doors,'handle/door'); contacts(latch,doors,'latch/door')
    contacts(roof,gables+sidewalls,'roof/support'); contacts(ridge,roof,'ridge/roof')
    contacts(gutters,roof,'gutter/roof'); contacts(connections,gutters,'downpipe connection/gutter'); contacts(pipes,connections,'downpipe/connection')
    # Dense interior samples of the intended closed gable face on both ends.
    for g in gables:
        z=(g[2][2]+g[3][2])/2
        misses=0; total=0
        for x in np.linspace(-3.4,3.4,35):
            top=5.62-abs(x)*1.78/3.5
            for y in np.linspace(3.85,top-.01,12):
                total+=1
                h=hit(g[1],2,x,y)
                if not (min(h,default=math.inf) <= z <= max(h,default=-math.inf)): misses+=1
        check(misses==0, f'{g[0]} closed gable: {misses}/{total} missing front/back triangle intersections')
    # Verify coverage of both roof slopes across the building and overhangs.
    for side in (-1,1):
        misses=0; total=0
        for x in np.linspace(.10,3.85,30)*side:
            for z in np.linspace(-5.3,5.3,25):
                total+=1
                h=[y for o in roof for y in hit(o[1],1,x,z)]
                expected=5.62-abs(x)*1.78/3.5
                if len(h)<2 or min(h)>expected+.03 or max(h)<expected-.03: misses+=1
        check(misses==0, f'roof slope {side}: {misses}/{total} missing thickness/coverage samples')
    return {'passed':not errors, 'checks':len(checks), 'failures':errors, 'details':checks,
            'limitations':'Contacts use world-space AABB proximity, not proof of solid intersection; gable and roof coverage are sampled triangle rays, not continuous watertightness or engineering certification.'}
