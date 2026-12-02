"""Finite transformed-triangle roof contact and closed-shell checks."""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/plaza-clock-tower'
MODEL = OUT / 'corrected.glb'


def transformed_parts(audit):
    parts = {}
    doc = audit.doc
    def walk(index, parent):
        node = doc['nodes'][index]
        if 'matrix' in node:
            local = np.array(node['matrix'], dtype=float).reshape((4, 4), order='F')
        else:
            x, y, z, w = node.get('rotation', [0, 0, 0, 1])
            local = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0], [0, 0, 0, 1]], dtype=float)
            local = local @ np.diag([*node.get('scale', [1, 1, 1]), 1])
            local[:3, 3] = node.get('translation', [0, 0, 0])
        world = parent @ local
        if 'mesh' in node:
            triangles = []
            for primitive in doc['meshes'][node['mesh']]['primitives']:
                assert primitive.get('mode', 4) == 4
                pos = np.asarray(audit.accessor(primitive['attributes']['POSITION'])[1], dtype=float)
                vertices = (np.c_[pos, np.ones(len(pos))] @ world.T)[:, :3]
                ids = np.asarray(audit.accessor(primitive['indices'])[1], dtype=int).reshape(-1)
                triangles.extend(vertices[ids].reshape((-1, 3, 3)))
            parts[node['name']] = np.asarray(triangles)
        for child in node.get('children', []):
            walk(child, world)
    for index in doc['scenes'][doc.get('scene', 0)]['nodes']:
        walk(index, np.eye(4))
    return parts


def ray_hits(triangles, origin, direction):
    hits = []
    for triangle in triangles:
        a, b, c = triangle
        e1, e2 = b-a, c-a
        p = np.cross(direction, e2)
        det = np.dot(e1, p)
        if abs(det) < 1e-12:
            continue
        inv = 1 / det
        s = origin-a
        u = np.dot(s, p) * inv
        q = np.cross(s, e1)
        v = np.dot(direction, q) * inv
        t = np.dot(e2, q) * inv
        if u >= -1e-8 and v >= -1e-8 and u+v <= 1+1e-8 and t >= 0:
            hits.append(float(t))
    return hits


def main():
    spec = importlib.util.spec_from_file_location('tower_roof_auditor', ROOT / 'ferramentas/roadside_return_point/audit.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    audit = module.RoadAudit(MODEL)
    result = audit.run()
    assert not result['errors'], result['errors']
    parts = transformed_parts(audit)
    roof = parts['Cobertura quatro aguas']
    crown = parts['Coroa superior']
    bottom = float(roof[:, :, 1].min())
    samples = []
    for x in (-1.25, -.6, 0, .6, 1.25):
        for z in (-1.25, -.6, 0, .6, 1.25):
            origin = np.array([x, bottom+.005, z])
            rh = ray_hits(roof, origin, np.array([0., -1., 0.]))
            ch = ray_hits(crown, origin, np.array([0., -1., 0.]))
            assert rh and ch, (x, z, rh, ch)
            gap = abs(min(rh)-min(ch))
            samples.append({'x': x, 'z': z, 'gap': gap})
            assert gap < 1e-5, samples[-1]
    # Weld only in audit memory, keeping exported source untouched.
    edges = {}
    volume = 0.
    for triangle in roof:
        vertices = [tuple(np.round(vertex, 7)) for vertex in triangle]
        volume += float(np.dot(triangle[0], np.cross(triangle[1], triangle[2]))) / 6
        for i in range(3):
            edge = tuple(sorted((vertices[i], vertices[(i+1) % 3])))
            edges[edge] = edges.get(edge, 0)+1
    assert all(count == 2 for count in edges.values()), edges
    assert volume > 0, volume
    # Observer negative control: lift only the roof; same contact rays must fail.
    lifted = roof.copy()
    lifted[:, :, 1] += .02
    origin = np.array([0., bottom+.025, 0.])
    assert abs(min(ray_hits(lifted, origin, np.array([0., -1., 0.])))-min(ray_hits(crown, origin, np.array([0., -1., 0.])))) > .01
    report = {'model_sha256': hashlib.sha256(MODEL.read_bytes()).hexdigest(), 'status': 'PASS', 'roof_crown_contact_samples': samples, 'weld_tolerance': 1e-7, 'two_face_edges': len(edges), 'signed_volume': volume, 'lifted_roof_control_rejected': True, 'limitations': 'Finite contact rays and roof edge closure; not full assembly self-intersection, structural, collision or engine acceptance.'}
    (OUT / 'roof-check.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('PASS roof triangle contact samples:', len(samples), 'closed edges:', len(edges))


if __name__ == '__main__':
    main()
