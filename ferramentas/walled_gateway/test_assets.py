#!/usr/bin/env python3
"""Independent offline GLB audit. No producer imports or Godot required.

python ferramentas/walled_gateway/test_assets.py [--glb PATH] [--opening X Y ZMIN ZMAX]
  [--expect MESHES PRIMITIVES TRIANGLES IMAGES] [--report PATH]
Opening is a world-space line segment parallel to Z; it verifies that particular
line is unobstructed, not an entire walkable volume. Choose it from the design,
not from observed geometry. Counts are exact, without invented target budgets.
Requires Pillow; uses the existing independent soviet_housing GLB audit.
"""
import argparse
import base64
import importlib.util
import io
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('independent_glb_audit', ROOT / 'ferramentas/soviet_housing/validate.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def matmul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def node_matrix(node):
    if 'matrix' in node:
        if any(k in node for k in ('translation', 'rotation', 'scale')) or len(node['matrix']) != 16:
            raise ValueError('invalid node matrix/TRS')
        return [[node['matrix'][c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    if not math.isclose(x*x+y*y+z*z+w*w, 1, abs_tol=1e-4):
        raise ValueError('node quaternion is not unit length')
    s = node.get('scale', [1, 1, 1]); t = node.get('translation', [0, 0, 0])
    m = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0],
         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0],
         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0], [0,0,0,1]]
    for r in range(3):
        for c in range(3): m[r][c] *= s[c]
        m[r][3] = t[r]
    if not all(math.isfinite(v) for row in m for v in row): raise ValueError('non-finite transform')
    return m


def hit_z(a, b, c, x, y, zmin, zmax):
    # Intersect a vertical-in-projection Z segment with a triangle, double sided.
    # A projection-degenerate triangle (edge-on to Z) is not detected.
    d = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
    if abs(d) < 1e-12: return False
    u = ((b[1]-c[1])*(x-c[0]) + (c[0]-b[0])*(y-c[1])) / d
    v = ((c[1]-a[1])*(x-c[0]) + (a[0]-c[0])*(y-c[1])) / d
    w = 1-u-v
    if min(u,v,w) < -1e-9: return False
    z = u*a[2]+v*b[2]+w*c[2]
    return zmin-1e-9 <= z <= zmax+1e-9


def scene_opening(audit, segment):
    x, y, zmin, zmax = segment
    if not all(math.isfinite(v) for v in segment) or zmin >= zmax:
        raise ValueError('opening must be finite with ZMIN < ZMAX')
    doc = audit.doc; nodes = doc.get('nodes', []); scenes = doc.get('scenes', [])
    scene = doc.get('scene', 0)
    if not scenes or not isinstance(scene, int) or not 0 <= scene < len(scenes): raise ValueError('no valid default scene')
    ident = [[float(r == c) for c in range(4)] for r in range(4)]
    hits = []; triangles = 0; seen = set()
    def visit(i, parent, ancestors):
        nonlocal triangles
        if not isinstance(i, int) or not 0 <= i < len(nodes) or i in ancestors or i in seen:
            raise ValueError('invalid, cyclic, or multiply parented scene node')
        seen.add(i); n = nodes[i]; m = matmul(parent, node_matrix(n))
        if 'skin' in n or 'weights' in n: raise ValueError('deformed nodes unsupported')
        if 'mesh' in n:
            mesh = doc['meshes'][n['mesh']]
            for pi, p in enumerate(mesh['primitives']):
                if p.get('mode', 4) != 4 or p.get('targets'): raise ValueError('only static triangle primitives supported')
                pos = audit.accessor(p['attributes']['POSITION'])[1]
                points = [tuple(sum(m[r][c]*((*v,1)[c]) for c in range(4)) for r in range(3)) for v in pos]
                ids = [v[0] for v in audit.accessor(p['indices'])[1]] if 'indices' in p else list(range(len(pos)))
                if len(ids) % 3 or any(k < 0 or k >= len(points) for k in ids): raise ValueError('invalid triangle indices')
                for j in range(0, len(ids), 3):
                    triangles += 1
                    if hit_z(*(points[k] for k in ids[j:j+3]), x,y,zmin,zmax): hits.append({'node': i, 'primitive': pi, 'triangle': j//3})
        for child in n.get('children', []): visit(child, m, ancestors | {i})
    for i in scenes[scene].get('nodes', []): visit(i, ident, set())
    if not triangles: raise ValueError('default scene has no triangles')
    return {'segment': list(segment), 'scene_triangles': triangles, 'intersection_count': len(hits), 'intersections': hits[:20], 'clear': not hits}


def run(path, opening=None, expected=None):
    from PIL import Image
    audit = validator.Audit(path)
    result = audit.run()
    errors = list(result['errors']); warnings = list(result['warnings'])
    counts = dict(result['statistics'])
    # The shared validator checks unit normals but does not check tangents.
    for mi, mesh in enumerate(audit.doc.get('meshes', [])):
        for pi, primitive in enumerate(mesh.get('primitives', [])):
            label = f'mesh {mi} primitive {pi}'
            try:
                attrs = primitive['attributes']
                mat = audit.doc.get('materials', [])[primitive['material']] if 'material' in primitive else {}
                if 'NORMAL' not in attrs:
                    errors.append(label + ': missing normals')
                if 'TANGENT' not in attrs:
                    if 'normalTexture' in mat: errors.append(label + ': normal texture without tangents (runtime generation unverified)')
                    continue
                ta, tangents = audit.accessor(attrs['TANGENT'])
                if ta['type'] != 'VEC4' or ta['componentType'] != 5126:
                    raise ValueError('TANGENT must be FLOAT VEC4')
                if 'NORMAL' not in attrs: raise ValueError('TANGENT without NORMAL')
                normals = audit.accessor(attrs['NORMAL'])[1]
                if len(tangents) != len(normals): raise ValueError('tangent/normal count mismatch')
                for j, (t, n) in enumerate(zip(tangents, normals)):
                    if abs(sum(v*v for v in t[:3])-1) > .02 or abs(sum(t[k]*n[k] for k in range(3))) > .01 or t[3] not in (-1, 1):
                        raise ValueError(f'invalid tangent at vertex {j} (unit/orthogonal/handedness)')
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                errors.append(f'{label}: {exc}')
    decoded = []
    for i, image in enumerate(audit.doc.get('images', [])):
        try:
            if 'bufferView' in image:
                data = bytes(audit.view(image['bufferView'])[0])
            elif image.get('uri', '').startswith('data:'):
                data = audit.read_uri(image['uri'])
            else: raise ValueError('image must be embedded')
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                if im.format not in ('PNG', 'JPEG'): raise ValueError('not PNG or JPEG')
                mime = {'PNG': 'image/png', 'JPEG': 'image/jpeg'}[im.format]
                if image.get('mimeType', mime) != mime: raise ValueError('MIME does not match decoded image')
                decoded.append({'index': i, 'format': im.format, 'size': list(im.size), 'mode': im.mode})
        except Exception as exc: errors.append(f'image {i}: {exc}')
    if not counts.get('triangles'): errors.append('no triangles')
    if expected is not None:
        for k, value in zip(('meshes', 'primitives', 'triangles', 'images'), expected):
            if counts.get(k) != value: errors.append(f'{k}: expected {value}, got {counts.get(k)}')
    aperture = {'status': 'not tested', 'reason': 'no design-space opening segment specified'}
    if opening is not None:
        try:
            aperture = scene_opening(audit, opening)
            aperture['status'] = 'clear' if aperture['clear'] else 'blocked'
            if not aperture['clear']: errors.append('opening segment intersects geometry')
        except Exception as exc:
            aperture = {'status': 'error', 'reason': str(exc)}
            errors.append('opening test: ' + str(exc))
    return {'asset': str(path), 'status': 'failed' if errors else 'passed_with_unchecked_opening' if opening is None else 'passed',
            'errors': errors, 'warnings': warnings, 'exact_counts': counts, 'decoded_images': decoded, 'opening': aperture,
            'limitations': ['Not full Khronos schema/extension validation', 'No Godot import, collision, or visual test', 'Opening segment does not prove a clear volume; edge-on triangles are not detected', 'Counts refer to mesh definitions; scene instances are counted separately in opening test']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--glb', type=Path, default=ROOT/'assets/environment_3d/walled_gateway/acesso_murado.glb')
    p.add_argument('--opening', type=float, nargs=4, metavar=('X','Y','ZMIN','ZMAX'))
    p.add_argument('--expect', type=int, nargs=4, metavar=('MESHES','PRIMITIVES','TRIANGLES','IMAGES'))
    p.add_argument('--report', type=Path, default=ROOT/'output/walled-gateway/test-validation.json')
    args = p.parse_args()
    try:
        result = run(args.glb, args.opening, args.expect)
    except Exception as exc:
        result = {'asset': str(args.glb), 'status': 'error', 'errors': [str(exc)]}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result['status'] in ('failed', 'error') else 0

if __name__ == '__main__': sys.exit(main())
