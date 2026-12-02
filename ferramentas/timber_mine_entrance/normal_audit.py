"""Read-only imported-GLB solid audit. Run in Mixar, not Godot:

mixar.exe -b --factory-startup --python-exit-code 5 --python ferramentas/timber_mine_entrance/normal_audit.py -- INPUT.glb [REPORT.json]

All imported mesh objects, including rock, are audited; each edge-connected
shell must be closed, consistently oriented, and have positive signed volume.
Coordinates and normals use full evaluated world transforms. A negative-scale
transform can reverse winding. Weld tolerance is 1e-5 world units (metres).
This does not detect self-intersection, nested cavities, or certify physicality.
"""
import hashlib
import itertools
import json
import math
import os
import sys

WELD = 1e-5


def audit_triangles(triangles):
    """Triangles: sequence of (three xyz positions, three xyz corner normals)."""
    vertices, buckets, edges, faces = [], {}, {}, []
    degenerate = bad_normals = 0
    min_dot = 1.0
    def weld(p):
        cell = tuple(math.floor(x / WELD) for x in p)
        candidates = []
        for offset in itertools.product((-1, 0, 1), repeat=3):
            key = tuple(cell[i] + offset[i] for i in range(3))
            for v in buckets.get(key, ()):
                d = sum((vertices[v][i] - p[i]) ** 2 for i in range(3))
                if d <= WELD ** 2: candidates.append((d, v))
        if candidates: return min(candidates)[1]
        v = len(vertices); vertices.append(p); buckets.setdefault(cell, []).append(v)
        return v
    for points, normals in triangles:
        if len(points) != 3 or len(normals) != 3 or not all(math.isfinite(x) for p in (*points, *normals) for x in p):
            raise ValueError('non-finite or malformed triangle')
        ids = tuple(weld(p) for p in points)
        a, b, c = points
        u = tuple(b[i]-a[i] for i in range(3)); v = tuple(c[i]-a[i] for i in range(3))
        cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        length = math.sqrt(sum(x*x for x in cross))
        invalid = len(set(ids)) < 3 or length <= 1e-14
        degenerate += invalid
        if not invalid:
            for n in normals:
                nl = math.sqrt(sum(x*x for x in n))
                dot = sum(cross[i]*n[i] for i in range(3))/(length*nl) if nl > 1e-15 else -1
                min_dot = min(min_dot, dot)
                bad_normals += dot <= 1e-6
        index = len(faces); faces.append((ids, points))
        for a, b in ((ids[0],ids[1]),(ids[1],ids[2]),(ids[2],ids[0])):
            edges.setdefault(tuple(sorted((a,b))), []).append((index,a,b))
    parent = list(range(len(faces)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for incidence in edges.values():
        for entry in incidence[1:]: parent[root(entry[0])] = root(incidence[0][0])
    components = {}
    for i in range(len(faces)): components.setdefault(root(i), []).append(i)
    result = []
    for group in components.values():
        group_set = set(group)
        relevant = [e for e in edges.values() if e[0][0] in group_set]
        nonmanifold = sum(len(e) != 2 for e in relevant)
        inconsistent = sum(len(e) == 2 and e[0][1:] != e[1][1:][::-1] for e in relevant)
        origin = faces[group[0]][1][0]
        terms = []
        for i in group:
            a,b,c = [tuple(p[j]-origin[j] for j in range(3)) for p in faces[i][1]]
            terms.append((a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6)
        volume = math.fsum(terms)
        result.append({'triangles':len(group), 'non_two_sided_edges':nonmanifold,
                       'inconsistent_edges':inconsistent, 'signed_volume':volume,
                       'pass':not nonmanifold and not inconsistent and volume > 1e-15})
    return {'pass':bool(faces) and not degenerate and not bad_normals and all(c['pass'] for c in result),
            'triangles':len(faces), 'degenerate_triangles':degenerate,
            'bad_corner_normals':bad_normals, 'min_face_corner_normal_dot':min_dot if faces else None,
            'components':result}


def audit_file(path):
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    graph = bpy.context.evaluated_depsgraph_get()
    objects = []
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        evaluated = ob.evaluated_get(graph); mesh = evaluated.to_mesh()
        try:
            matrix = evaluated.matrix_world
            if abs(matrix.to_3x3().determinant()) < 1e-15: raise ValueError('singular transform: '+ob.name)
            normal_matrix = matrix.to_3x3().inverted().transposed()
            mesh.calc_loop_triangles()
            tris = []
            for tri in mesh.loop_triangles:
                points = [tuple(matrix @ mesh.vertices[i].co) for i in tri.vertices]
                normals = [tuple(normal_matrix @ mesh.corner_normals[i].vector) for i in tri.loops]
                tris.append((points, normals))
            objects.append({'name':ob.name, **audit_triangles(tris)})
        finally: evaluated.to_mesh_clear()
    with open(path,'rb') as f: digest = hashlib.sha256(f.read()).hexdigest()
    return {'pass':bool(objects) and all(o['pass'] for o in objects), 'input':os.path.abspath(path),
            'sha256':digest, 'weld_distance':WELD, 'objects':objects,
            'limitations':'No self-intersection or cavity nesting test; edge-connected shells treated as independent positive-volume solids. Face/corner dot must be positive; sharp smooth normals may fail.'}


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) not in (1,2): raise ValueError('expected INPUT.glb [REPORT.json] after --')
    report = audit_file(args[0]); text = json.dumps(report, indent=2, allow_nan=False); print(text)
    if len(args) == 2:
        with open(args[1], 'w', encoding='utf-8') as f: f.write(text+'\n')
    if not report['pass']: raise RuntimeError('solid audit failed')


if __name__ == '__main__': main()
